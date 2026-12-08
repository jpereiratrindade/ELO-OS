#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Physical Pi trial only. Keep the existing framebuffer boot recoverable.
set -eu
state=/var/lib/elo-hdmi-trial
boot=/run/elo-hdmi-boot
self=/usr/sbin/elo-hdmi-trial
mount_boot() {
    mkdir -p "$boot"
    mount -t vfat /dev/mmcblk0p1 "$boot"
}
restore() {
    mount_boot
    cp "$state/cmdline.before" "$boot/cmdline.txt"
    sync
    umount "$boot"
    rm -f /etc/modules-load.d/elo-hdmi.conf "$state/armed"
    echo rolled-back > "$state/phase"
    sync
}
case "${1:-}" in
    arm)
        [ "$(uname -m)" = aarch64 ]
        [ -c /dev/watchdog0 ]
        [ ! -e "$state/armed" ]
        mkdir -p "$state"
        mount_boot
        grep -q 'module_blacklist=vc4' "$boot/cmdline.txt"
        [ ! -e "$state/cmdline.before" ] || { umount "$boot"; exit 1; }
        cp "$boot/cmdline.txt" "$state/cmdline.before"
        sed 's/ module_blacklist=vc4//g' "$state/cmdline.before" > "$boot/cmdline.txt"
        echo first-boot > "$state/phase"
        touch "$state/armed"
        sync
        umount "$boot"
        echo 'Trial armed. Reboot explicitly; VC4 remains manually loaded until commit.'
        ;;
    boot)
        [ -e "$state/armed" ] || exit 0
        if [ "$(cat "$state/phase")" = first-boot ]; then
            echo testing > "$state/phase"
            sync
            nohup "$self" timeout > "$state/recovery.log" 2>&1 < /dev/null &
        else
            restore
            reboot -f
        fi
        ;;
    timeout)
        sleep 180
        [ -e "$state/armed" ] || exit 0
        restore
        reboot -f
        ;;
    load)
        [ -e "$state/armed" ]
        [ "$(cat "$state/phase")" = testing ]
        nohup watchdog -F -T 15 -t 5 /dev/watchdog0 > "$state/watchdog.log" 2>&1 < /dev/null &
        echo $! > "$state/watchdog.pid"
        nohup "$self" watchdog-deadline > "$state/watchdog-deadline.log" 2>&1 < /dev/null &
        modprobe i2c_brcmstb
        modprobe snd_soc_hdmi_codec
        modprobe vc4
        ;;
    watchdog-deadline)
        sleep 75
        [ -e "$state/armed" ] || exit 0
        kill -KILL "$(cat "$state/watchdog.pid")"
        ;;
    commit)
        [ -e "$state/armed" ]
        [ -d /sys/module/vc4 ]
        grep -q vc4 /proc/asound/cards
        read -r magic token pid stamp sequence status page digest < /run/elo-client/health
        [ "$magic" = ELO_HEALTH_V1 ] && [ "$status" = READY_LOCAL ]
        kill -0 "$pid"
        printf "%s\n" i2c_brcmstb snd_soc_hdmi_codec vc4 > /etc/modules-load.d/elo-hdmi.conf
        rm "$state/armed"
        echo committed > "$state/phase"
        sync
        kill -TERM "$(cat "$state/watchdog.pid")"
        ;;
    rollback)
        restore
        reboot -f
        ;;
    *) echo 'Usage: elo-hdmi-trial arm|boot|load|commit|rollback' >&2; exit 2 ;;
esac
