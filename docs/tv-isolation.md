# TV Gaming Isolation (Hyprland / Omarchy)

Opt-in Hyprland/Omarchy setup for running Steam Big Picture and gamepad titles on a secondary TV (`HDMI-A-2`, Hisense 4K 120 Hz) while keeping keyboard and mouse isolated on the desk monitor (`HDMI-A-3`, ASUS 1080p).

Apply with:

```sh
cd ansible
ansible-playbook configure-tv-isolation.yml
```

Override monitor names, positions, workspaces, or keybindings in `ansible/host_vars/localhost.yml` using `dg_tv_isolation_*` variables (see `ansible/group_vars/all/tv_isolation.yml`).

## What It Configures

- `~/.local/bin/omarchy-tv-isolation`: manages the monitor barrier and focus/cursor rescue.
  - `lock`: separates `HDMI-A-2` (`0x0`) and `HDMI-A-3` (`2400x0`) with a 480 px logical gap so the pointer cannot cross accidentally in either direction.
  - `unlock`: restores the shared edge (`HDMI-A-2=0x0`, `HDMI-A-3=1920x0`).
  - `focus-desk` / `focus-tv`: focuses the target monitor and moves the cursor to its logical center.
- `~/.config/hypr/tv_gaming_isolation.lua` (loaded from `~/.config/hypr/hyprland.lua`):
  - Sets `misc.focus_on_activate = false` so background Steam/Rockstar/Wine helper windows cannot steal keyboard focus.
  - Pins `Steam Big Picture Mode` to workspace `21 silent` (`tile = true`, `fullscreen = true`, `no_follow_mouse = true`) so it never collapses to a small floating window when a game opens or exits.
  - Pins `^steam_app_\d+$` and `steam-game` windows to workspace `22 silent` (`no_follow_mouse = true`) and restores workspace `21` on the TV when the game closes without pulling focus away from the desk monitor.
- Default keybindings in `~/.config/hypr/bindings.lua`:
  - `SUPER + F11`: toggle monitor mouse barrier (`lock` / `unlock`).
  - `SUPER + F12`: rescue mouse and keyboard focus back to the desk monitor.
  - `SUPER + SHIFT + F12`: move mouse and keyboard focus to the TV.

## Known Single-Seat Limitations

Because Hyprland uses a single Wayland seat:

1. **Steam Big Picture without focus:** when unfocused, Steam switches the 8BitDo controller to Desktop Config (`app 413080`) and ignores gamepad navigation in Big Picture. Use `SUPER + SHIFT + F12` to browse Big Picture and `SUPER + F12` once the game is running.
2. **RDR2 HDR on focus loss:** RDR2 drops from exclusive Fullscreen (`windowed=0`) to Windowed Borderless (`windowed=2`) when it loses window focus, which turns off HDR (`HDMI-A-2` returns to `cm=srgb`). Forcing `cm = "hdr"` on `HDMI-A-2` while RDR2 runs unfocused blanked the TV and was reverted. Full simultaneous HDR + unfocused Big Picture requires a nested compositor on the TV output.
