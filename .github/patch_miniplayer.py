#!/usr/bin/env python3
"""Apply the iOS 18 Apple Music-style mini player animation changes.

The build starts from the cached iOS 18 source archive (build 5). This script
applies the exact source changes on top of it before xcodebuild runs.
"""
from pathlib import Path


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"missing expected snippet: {label}")
    if text.count(old) != 1:
        raise SystemExit(f"snippet is not unique: {label}")
    return text.replace(old, new, 1)


content_view = Path("MeloX/App/ContentView.swift")
source = content_view.read_text()

source = replace_once(
    source,
    r'''    @Environment(\.scenePhase) private var scenePhase
    @Environment(\.horizontalSizeClass) private var horizontalSizeClass
''',
    r'''    @Environment(\.scenePhase) private var scenePhase
    @Environment(\.accessibilityReduceMotion) private var accessibilityReduceMotion
    @Environment(\.horizontalSizeClass) private var horizontalSizeClass
''',
    "reduce motion environment",
)

source = replace_once(
    source,
    "        .animation(.snappy(duration: 0.25), value: isMiniPlayerVisible(for: tab))\n",
    "",
    "old snappy animation",
)

old_accessory = r'''    @ViewBuilder
    private func miniPlayerAccessory(for tab: AppTab) -> some View {
        if isMiniPlayerVisible(for: tab) {
            miniPlayer
                .padding(.horizontal, 12)
                .padding(.vertical, 6)
                .background(
                    .ultraThinMaterial,
                    in: RoundedRectangle(cornerRadius: 24, style: .continuous)
                )
                .overlay {
                    RoundedRectangle(cornerRadius: 24, style: .continuous)
                        .strokeBorder(.white.opacity(0.16), lineWidth: 0.8)
                }
                .shadow(color: .black.opacity(0.18), radius: 14, y: 4)
                .padding(.horizontal, 12)
                .padding(.bottom, 6)
                .transition(.move(edge: .bottom).combined(with: .opacity))
        }
    }'''

new_accessory = r'''    @ViewBuilder
    private func miniPlayerAccessory(for tab: AppTab) -> some View {
        let isVisible = isMiniPlayerVisible(for: tab)
        ZStack(alignment: .bottom) {
            if isVisible {
                miniPlayerCard
                    .transition(.move(edge: .bottom))
            }
        }
        .frame(maxWidth: .infinity, alignment: .bottom)
        .clipped()
        .animation(
            accessibilityReduceMotion
                ? nil
                : .spring(response: 0.44, dampingFraction: 0.86),
            value: isVisible
        )
    }

    private var miniPlayerCard: some View {
        miniPlayer
            .padding(.horizontal, 12)
            .padding(.vertical, 6)
            .background(
                .ultraThinMaterial,
                in: RoundedRectangle(cornerRadius: 24, style: .continuous)
            )
            .overlay {
                RoundedRectangle(cornerRadius: 24, style: .continuous)
                    .strokeBorder(.white.opacity(0.16), lineWidth: 0.8)
            }
            .shadow(color: .black.opacity(0.14), radius: 10, y: 3)
            .padding(.horizontal, 12)
            .padding(.bottom, 6)
    }'''

source = replace_once(source, old_accessory, new_accessory, "mini player accessory")
assert ".transition(.move(edge: .bottom).combined(with: .opacity))" not in source
assert ".snappy(duration: 0.25, value: isMiniPlayerVisible" not in source
assert ".spring(response: 0.44, dampingFraction: 0.86)" in source
content_view.write_text(source)

mini_player = Path("MeloX/Features/Player/MiniPlayer/MiniPlayerView.swift")
player_source = mini_player.read_text()

player_source = replace_once(
    player_source,
    r'''                .buttonStyle(.plain)
                .accessibilityLabel(Text(verbatim: song.accessibleName))''',
    r'''                .buttonStyle(MiniPlayerExpandButtonStyle())
                .accessibilityLabel(Text(verbatim: song.accessibleName))''',
    "expand button style",
)

old_gesture = r'''    private var trackSwipeGesture: some Gesture {
        DragGesture(minimumDistance: 28)
            .onEnded { value in
                guard abs(value.translation.width) > abs(value.translation.height) else { return }
                if value.translation.width < 0 {
                    Task { await player.next() }
                } else {
                    Task { await player.previous() }
                }
            }
    }
}'''

new_gesture = r'''    private var trackSwipeGesture: some Gesture {
        DragGesture(minimumDistance: 24)
            .onEnded { value in
                let horizontal = value.translation.width
                let vertical = value.translation.height
                guard abs(horizontal) > abs(vertical) else {
                    if vertical <= -28 {
                        onExpand()
                    }
                    return
                }
                guard abs(horizontal) >= 28 else { return }
                if horizontal < 0 {
                    Task { await player.next() }
                } else {
                    Task { await player.previous() }
                }
            }
    }
}

private struct MiniPlayerExpandButtonStyle: ButtonStyle {
    @Environment(\.accessibilityReduceMotion) private var accessibilityReduceMotion

    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(
                accessibilityReduceMotion
                    ? 1
                    : (configuration.isPressed ? 0.98 : 1)
            )
            .opacity(configuration.isPressed ? 0.86 : 1)
            .animation(
                accessibilityReduceMotion
                    ? nil
                    : .easeOut(duration: 0.15),
                value: configuration.isPressed
            )
    }
}'''

player_source = replace_once(player_source, old_gesture, new_gesture, "swipe gesture and press style")
assert "MiniPlayerExpandButtonStyle" in player_source
mini_player.write_text(player_source)

print("Applied Apple Music-style mini player animation patch.")
