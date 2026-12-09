# Dedicated Dual-GPU TV Console Mode (`seat-tv`)

Opt-in multiseat architecture for hosts where the desk monitor and the TV are wired to separate GPUs:

- **Desk (`seat0`)**: AMD Ryzen iGPU (ASUS `HDMI-A-3`), desk keyboard and mouse, PipeWire audio, and `tibia-mouse-hotkeys`.
- **TV (`seat-tv`)**: NVIDIA RTX 4060 (`ATTRS{vendor}=="0x10de"`, Hisense `HDMI-A-2`), running an on-demand minimal Hyprland session + ephemeral restricted `tv-console` Docker container with Steam Big Picture (`-gamepadui`) and 8BitDo controller.

## Apply

```sh
cd ansible
ansible-playbook configure-tv-console.yml --ask-become-pass
```

After the first apply, trigger udev for the DRM subsystem (or reboot) and log out/back in once so `seat0` Hyprland releases DRM master on the NVIDIA card:

```sh
sudo udevadm trigger --subsystem-match=drm --action=change
loginctl list-seats   # should list seat0 and seat-tv
```

## PCI Bus Renumbering Safety (eGPU / OCuLink)

- The udev rule (`/etc/udev/rules.d/72-seat-tv-rtx4060.rules`) matches the dedicated TV GPU by **PCI Vendor ID (`0x10de`)** rather than a hardcoded PCI bus address.
- `seat0` does **not** set a hardcoded `AQ_DRM_DEVICES` override in `~/.config/uwsm/env.d/`, so the host still boots cleanly into Omarchy on the AMD iGPU even when the NVIDIA GPU is disconnected or PCI bus numbers shift across boots.
- `~/.local/bin/tv-console-hyprland` resolves the NVIDIA `/dev/dri/card*` node dynamically at service start.

## Usage (On Demand)

From the Omarchy menu (`Super+Alt+Space` -> **TV Console** -> **Start TV Console** / **Stop TV Console**, registered in `~/.config/omarchy/extensions/omarchy-menu.jsonc`), or from a terminal:

```sh
omarchy-tv-console start    # starts seat-tv Hyprland + tv-console Steam Big Picture on Hisense
omarchy-tv-console status   # shows seats, systemd service, and tv-console container state
omarchy-tv-console stop     # stops tv-console container and seat-tv Hyprland
```

## Isolation Guarantees

- **Zero mouse/keyboard interference**: `seat-tv` has no keyboard or mouse attached. `seat0` Hyprland never opens the NVIDIA DRM master, so the Hisense does not exist as a desktop monitor.
- **Display socket isolation**: the ephemeral `tv-console` Docker container reuses the restricted `gaming` snapshot image, `config/docker/gaming-seccomp.json`, Steam library, and `4 GiB /dev/shm`, but bind-mounts **only** `seat-tv`'s Wayland/XWayland sockets (never `seat0`'s `wayland-1` or `X0`).
- **Dedicated TV audio (`tv-console-hdmi`)**: `tv-console-steam` creates a persistent PipeWire server-side virtual sink (`module-null-sink` `sink_name=tv-console-hdmi`, `priority.session=0`) bridged by `module-loopback` to `alsa_output.pci-0000_01_00.1.hdmi-stereo` with `sink_output_properties='node.dont-fallback=true'` (without `sink_dont_move=true`). The container pins `PULSE_SINK=tv-console-hdmi`, preventing game audio init failures during HDMI modesets while ensuring the loopback waits for the Hisense sink instead of falling back to desktop headphones. Both modules are unloaded on exit.
- **Workspace & HDR layout**: `~/.config/hypr-tv/hyprland.lua` runs `HDMI-A-2` at 3840×2160 @ 120 Hz 10-bit in `cm = "hdr"` (`cm_auto_hdr = 1`, `vrr = 2`, `disable_watchdog_warning = true`), avoiding live SDR→HDR modesets and `nvidia-drm` 3-second `Flip event timeout` stalls during game launch. It keeps Steam Big Picture on workspace `1` (`suppress_event = "activate activatefocus"`), puts `^steam_app_\d+$` games alone on workspace `2`, and returns to workspace `1` on `window.destroy` only when workspace `2` has no remaining windows. `tv-console-steam` also passes `TZ` resolved from `readlink -f /etc/localtime` so Steam Big Picture's clock displays local time without breaking `Intl.DateTimeFormat`.
- **Silent Wayland virtual keyboard + pointer (`tv-console-virtual-input`)**: `seat-tv` has no physical keyboard or mouse attached, so `hyprland-tv.lua` starts `~/.local/bin/tv-console-virtual-input`, a silent pure-Python Wayland client that registers both `zwp_virtual_keyboard_v1` and `zwlr_virtual_pointer_v1` on `seat-tv`. This makes Hyprland advertise `WL_SEAT_CAPABILITY_KEYBOARD | WL_SEAT_CAPABILITY_POINTER`: the keyboard capability makes Hyprland send `wl_keyboard.enter` to fullscreen Wayland games (required for `winewayland.drv` / RDR2 to hold exclusive Fullscreen and real HDR10 calibration), and the pointer capability gives `winewayland.drv` a non-NULL `wl_pointer` so `wp_pointer_warp_v1.warp_pointer` never aborts `libwayland-client` with `"null value passed for arg 1"`. Neither virtual device emits events.
- **Isolated `XDG_RUNTIME_DIR`**: `tv-console-hyprland` sets `XDG_RUNTIME_DIR=/run/user/$uid/tv-console` and unsets `DBUS_SESSION_BUS_ADDRESS` so Hyprland's built-in exit hook (`systemctl --user stop graphical-session.target`) cannot reach `seat0`'s session bus when `omarchy-tv-console stop` runs.
- **`tibia-mouse-hotkeys` compatibility**: `~/.config/hypr-tv/hyprland.lua` does not load Omarchy defaults or run `systemctl --user import-environment`, keeping `seat0`'s `HYPRLAND_INSTANCE_SIGNATURE`, `WAYLAND_DISPLAY`, and `uaccess` input ACLs untouched.

## Rollback

```sh
omarchy-tv-console stop
sudo rm -f /etc/udev/rules.d/72-seat-tv-rtx4060.rules /etc/systemd/system/tv-console.service
sudo udevadm control --reload-rules && sudo udevadm trigger --subsystem-match=drm --action=change
sudo systemctl daemon-reload
```

Then log out and log back in to return `HDMI-A-2` to `seat0`.
