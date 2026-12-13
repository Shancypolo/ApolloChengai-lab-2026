# J Notes 1.2.0 requirements review

**Overall assessment.** The requested editing, desktop, storage and packaging features are implemented, with an approximate screen-corner match and remaining live checks for login, Spaces and pointer-driven resizing.

The latest instructions govern where requests changed over time. Each row gives one assessment, including what was tested or remains uncertain.

## Project and delivery

| Requirement | Assessment |
| --- | --- |
| Create MP2_1 and keep edits there | **Met.** Source, documentation, test materials, design captures and the [DMG](J%20Notes.dmg) live in this folder. |
| Ask many questions early | **Met.** Early questions established launch behavior, tray type, numbering, languages, storage, task behavior, dimensions and optional features. |
| Python for all logic and data manipulation | **Met.** Python implements the model, persistence and interactions, with PyObjC for native Mac views and a shell script for packaging. |
| Readable, unencrypted data in one or two formats under UserData | **Met.** A single UTF-8 JSON file holds app data, while macOS manages its own login registration and permissions. |
| Installed copy uses this Mac’s original MP2_1/UserData | **Met.** The installer embeds this folder’s absolute path, so moving the project requires rebuilding. |
| Finished Mac app named J Notes, source and packaged disk image | **Delivered for local use.** The Apple silicon build includes the Python runtime and an ad hoc signature, with no Developer ID or Apple notarization. |
| Simple guide for someone with the folder | **Met.** [README](README.md) covers installation, updating, everyday use and data location, with [build notes](BUILD.md) separate. |
| Explain Apple notarization | **Met.** The explanation covered Apple’s automated malware and signing checks, the ticket and the missing signing identity. |
| Use online research, native visual control and Short Circuit | **Met with limits.** Earlier research and the engineering workflow informed the build, and live Mac checks supplemented automated tests where pointer automation failed. |

## Design

| Requirement | Assessment |
| --- | --- |
| Follow Apple Mac design guidance with a Python core | **Implemented.** AppKit supplies windows, SF Symbols, system typography, native text editing, menus and keyboard behavior as documented in [build references](BUILD.md). |
| Optimize for a MacBook with keyboard and trackpad | **Implemented.** The app uses point-based layouts, Retina rendering, pointer targets and keyboard shortcuts, with no touchscreen dependency. |
| Morandi palette and rounded, flat real-world stationery | **Implemented.** Six paper colors, a folded corner, binder rings and ruled rows distinguish the sheet types. |
| Generate an ideal image, compare screenshots and refine | **Close visual match.** The [comparison](Design/Checks.md) records the iterations and deliberate differences introduced by subsequent requests. |
| Square 260 × 260 sticky and vertical 260 × 380 notepad | **Met.** Both use the chosen starting sizes in points and can subsequently resize. |
| Smaller top bar and rounded windows | **Met.** The sheet bar is 36 points including bottom padding, down from 42 originally, and Settings retains native rounded corners with a transparent title bar. |
| Match the 2025 MacBook Pro display radius using non-Apple research | **Approximate.** The sheets use the 12-point screen radius in [ibelick’s notched 14-inch MacBook Pro design reference](https://usedeft.dev/skills/ibelick/device-frames), which is a mockup guide for a later model, not a physical measurement of the 2025 panel. |
| Uniform icons and padding below controls and numbers | **Met.** Header symbols and the color disc use a common 14-point nominal size with extra space beneath the controls. |
| Direct top-bar color, text size and delete controls without an ellipsis | **Met.** Both types expose a circular color dropdown, minus button, current point size, plus button and trash can. |

## Desktop and launch

| Requirement | Assessment |
| --- | --- |
| Modern Stickies-style desktop app | **Implemented.** Independent, editable sheets stay on the desktop while Settings opens as a normal window. |
| Above desktop icons and below ordinary windows | **Verified by level.** Native tests place sheets and tray above the icon layer and one level below ordinary windows. |
| Only the current desktop | **Configured.** Panels do not join all Spaces, although a live desktop-switch test remains outstanding. |
| Movable, collapsible desktop tray with sticky and list tools | **Met.** The grip moves the tray, its chevron toggles it and Settings can reset its position. |
| Drag either tool to create a sheet | **Tested with simulated drags.** Both drag handlers and click creation passed, while live drag automation could not target the desktop layer. |
| Move sheets and lock positions | **Met.** The user confirmed window dragging and native tests verified that locking prevents header movement. |
| Launch Settings, menu bar icon and sticky when empty | **Met.** A manual launch opens Settings and supplies one sticky only if neither notes nor lists exist. |
| Menu bar only, no Dock icon | **Met.** The packaged app uses accessory mode and a menu bar item. |
| Optional quiet launch at login | **Implemented, partly verified.** The login switch uses Apple Service Management and the quiet startup path was tested without changing the Mac’s login settings or signing out. |
| Restore notes and settings across sessions | **Verified.** Tests reload content, sheet positions and sizes, preferences and task order from disk. |

## Editing and behavior

| Requirement | Assessment |
| --- | --- |
| English, Chinese, emoji and normal Mac input | **Verified for text.** Native editors displayed multilingual text and emoji in live checks, though every input method was not individually tested. |
| English and Simplified Chinese interface | **Met.** The Settings language selector switched both ways in a live test. |
| Global font size and individual sheet adjustments | **Met.** Settings applies 12–24 points across sheets and the header adjusts a single sheet with a live numeric readout. |
| Shared light centered numbers, with deleted numbers reused | **Met.** New notes and lists share the lowest available positive number, shown in light type at the center of the bar. |
| Check, uncheck and delete tasks | **Met.** Circles toggle completion, and × removes an individual task immediately. |
| Strike through completed tasks and move them to the bottom | **Met.** The display groups checked rows below active tasks and applies strikethrough. |
| Uncheck to restore original position | **Met going forward.** Task creation order survives restarts, with older lists using their last saved order because earlier versions discarded the original sequence. |
| Confirm deletion of every whole sheet | **Met.** The trash button requests confirmation even for an empty sheet, with Cancel as the default. |
| Drag sheet borders and corners to resize | **Tested with simulated input.** All eight targets passed native hit testing and simulated drags resized both types, while physical pointer dragging of a border remains unverified. |
| Automatically extend vertically for overflowing input | **Met.** Wrapped text and new rows grow sheets up to the usable screen height, after which content scrolls. |
| Research alternatives and honor selected extras | **Met.** [Stickies](https://support.apple.com/en-gb/guide/stickies/stk34871/mac) and [DeskMemo](https://apps.apple.com/us/app/deskmemo/id6755623548) informed the choices of paper colors and locking, with sheet collapse, transparency, search and recovery omitted as requested. |
| Use visual control to verify all requirements | **Partial.** Live checks covered key interactions, while automated checks covered additional cases and the limitations are listed above. |
