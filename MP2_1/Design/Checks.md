# J Notes visual checks

[Generated concept](Reference.png) · [Settings](settings.png) · [简体中文](zh.png) · [Sticky](sticky.png) · [Checklist](todo.png) · [Tray](tray.png)

The five PNGs alongside the concept are native AppKit content-view captures at 2×. Window shadows and title bars belong to macOS and are outside these captures.

| View | Changes after comparing the reference | Deliberate differences |
| --- | --- | --- |
| Sticky | Folded lower corner, warmer paper and lighter controls | Uniform user-selected text size for the whole note |
| Checklist | Two binding rings, full-height ruled lines, inline Add Item and checked rows at the bottom | Rings stay inside the 260 × 380 point frame |
| Tray | Horizontal controls, divider and miniature folded paper | Symbols distinguish the two tools without relying on color |
| Settings | Centered folded-paper icon, muted square swatches and equal-width buttons | Native controls, login explanation and tray instructions |

The source tests simulate drag positions and confirmation responses. They check the desktop level against the system icon level and normal window level, and check that the desktop panels do not opt into all Spaces. Actual login and switching macOS Spaces require a live desktop session.

Live checks on the unlocked Mac covered launch from the DMG, the font stepper, both interface languages, and closing Settings with ⌘W. The isolated native launcher also showed multilingual text, checklist creation, strikethrough, task removal, the paper menu, and the deletion dialog. Visual drag automation returned noWindowsAvailable, including with a standard test window. Both drag handlers passed simulated pointer tests. Login registration was left off.

## Version 1.1

The top bar now contains a color cycle button, two font controls and a trash can. A live test confirmed that changing color and text size worked and entering 13 bilingual lines increased the sheet height to 330 points. Native hit tests covered all four edges and corners. Simulated drags exercised both sheets, including persistence and text wrapping. The visual control tool could not target a desktop edge for a live drag.

The 16-point continuous radius approximates the rounded display corners described in [Apple’s 2025 MacBook Pro specifications](https://support.apple.com/en-ie/125405). Apple gives no radius in those specifications.

## Version 1.2

The sheet header now has a color dropdown and a numeric font control with minus and plus buttons. Live checks changed the paper to Sage and stepped the size from 16 to 17 and back. The 12-point continuous corner is based on the notched 14-inch model in [ibelick’s device frame guide](https://usedeft.dev/skills/ibelick/device-frames). Its table is a visual reference, not an exact 2025 measurement. See the [requirements review](../REQUIREMENTS.md) for the complete assessment.
