#!/usr/bin/env python3

import dbus
import dbus.service
import dbus.mainloop.glib
import json
import subprocess
import os
import re
import glob
import time

from gi.repository import GLib

BUS = "org.gnome.Mutter.DisplayConfig"
PATH = "/org/gnome/Mutter/DisplayConfig"


def hyprctl(*args):
    return subprocess.check_output(
        ["hyprctl", *args],
        text=True,
        timeout=5
    ).strip()


def monitors():
    return json.loads(hyprctl("-j", "monitors"))


def properties(values=None):
    return dbus.Dictionary(values or {}, signature="sv")


def monitor_modes(monitor):
    current = (monitor["width"], monitor["height"])
    modes = {current: monitor.get("refreshRate", 60.0)}

    for mode in monitor.get("availableModes", []):
        match = re.match(
            r"(\d+)x(\d+)@([\d.]+)", mode
        )
        if match:
            w, h, refresh = match.groups()
            modes[(int(w), int(h))] = float(refresh)

    for connector in glob.glob(
        f"/sys/class/drm/card*-{monitor['name']}/modes"
    ):
        with open(connector) as file:
            for line in file:
                match = re.fullmatch(
                    r"(\d+)x(\d+)", line.strip()
                )
                if match:
                    w, h = map(int, match.groups())
                    modes.setdefault((w, h), 60.0)

    return modes


class DisplayBridge(dbus.service.Object):

    def __init__(self, name):
        super().__init__(name, PATH)
        self.serial = 1
        self.previous_state = None

    @dbus.service.method(
        BUS,
        in_signature="",
        out_signature=(
            "ua(uxiiiiiuaua{sv})"
            "a(uxiausauaua{sv})"
            "a(uxuudu)ii"
        )
    )
    def GetResources(self):
        print("GetResources: legacy API", flush=True)

        crtcs = []
        outputs = []
        modes = []

        for index, monitor in enumerate(monitors()):
            connector = monitor["name"]
            current = (monitor["width"], monitor["height"])
            current_mode = -1
            output_modes = []

            for (width, height), refresh in monitor_modes(
                monitor
            ).items():

                mode_id = len(modes)

                modes.append((
                    mode_id,
                    dbus.Int64(mode_id),
                    width,
                    height,
                    float(refresh),
                    dbus.UInt32(0)
                ))

                output_modes.append(mode_id)

                if (width, height) == current:
                    current_mode = mode_id

            crtcs.append((
                index,
                dbus.Int64(index),
                monitor["x"],
                monitor["y"],
                monitor["width"],
                monitor["height"],
                current_mode,
                dbus.UInt32(monitor.get("transform", 0)),
                list(range(8)),
                properties()
            ))

            outputs.append((
                index,
                dbus.Int64(index),
                index,
                [index],
                connector,
                output_modes,
                [],
                properties({
                    "vendor": dbus.String("Parallels"),
                    "product": dbus.String("Virtual Display"),
                    "serial": dbus.String(connector),
                    "display-name": dbus.String(connector),
                    "primary": dbus.Boolean(index == 0),
                    "presentation": dbus.Boolean(False),
                    "width-mm": dbus.Int32(
                        monitor.get("physicalWidth", 0)
                    ),
                    "height-mm": dbus.Int32(
                        monitor.get("physicalHeight", 0)
                    )
                })
            ))

        return (
            dbus.UInt32(self.serial),
            crtcs,
            outputs,
            modes,
            dbus.Int32(16384),
            dbus.Int32(16384)
        )

    @dbus.service.method(
        BUS,
        in_signature="",
        out_signature=(
            "ua((ssss)a(siiddada{sv})a{sv})"
            "a(iiduba(ssss)a{sv})a{sv}"
        )
    )
    def GetCurrentState(self):
        print("GetCurrentState", flush=True)

        physical = []
        logical = []

        for index, monitor in enumerate(monitors()):
            name = monitor["name"]
            scale = float(monitor["scale"])

            spec = (
                name,
                monitor.get("make") or "Parallels",
                monitor.get("model") or "Virtual Display",
                monitor.get("serial") or name
            )

            current = (
                monitor["width"],
                monitor["height"]
            )

            modes = []

            for (width, height), refresh in monitor_modes(
                monitor
            ).items():

                supported = sorted({
                    1.0,
                    scale,
                    2.0
                })

                modes.append((
                    f"{width}x{height}",
                    width,
                    height,
                    float(refresh),
                    scale,
                    supported,
                    properties({
                        "is-current": dbus.Boolean(
                            (width, height) == current
                        ),
                        "is-preferred": dbus.Boolean(
                            (width, height) == current
                        )
                    })
                ))

            physical.append((
                spec,
                modes,
                properties({
                    "display-name": dbus.String(name),
                    "is-builtin": dbus.Boolean(False)
                })
            ))

            logical.append((
                monitor["x"],
                monitor["y"],
                scale,
                dbus.UInt32(monitor.get("transform", 0)),
                dbus.Boolean(index == 0),
                [spec],
                properties()
            ))

        return (
            dbus.UInt32(self.serial),
            physical,
            logical,
            properties({
                "layout-mode": dbus.UInt32(1),
                "supports-changing-layout-mode":
                    dbus.Boolean(False)
            })
        )

    @dbus.service.method(
        BUS,
        in_signature="uua(iiduba(ssa{sv}))a{sv}",
        out_signature=""
    )
    def ApplyMonitorsConfig(
        self, serial, method, logical, props
    ):
        print(
            f"ApplyMonitorsConfig: serial={serial}, "
            f"method={method}, config={logical}",
            flush=True
        )

        if os.path.exists(os.path.expanduser("~/.config/hypr/parallels-fixed-monitors")):
            raise dbus.exceptions.DBusException("Fixed monitor configuration enabled")

        if serial != self.serial:
            raise dbus.exceptions.DBusException(
                "Stale configuration serial",
                name="org.freedesktop.DBus.Error.AccessDenied"
            )

        if int(method) not in (0, 1, 2):
            raise dbus.exceptions.DBusException(
                "Invalid configuration method",
                name="org.freedesktop.DBus.Error.InvalidArgs"
            )

        current = {
            m["name"]: m for m in monitors()
        }

        requests = []

        for x, y, scale, transform, primary, outputs in logical:

            for connector, mode_id, options in outputs:
                connector = str(connector)
                if not re.fullmatch(r"Virtual-[0-9]+", connector):
                    raise dbus.exceptions.DBusException("Only virtual outputs are supported")
                mode_id = str(mode_id).split("@", 1)[0]

                if connector not in current:
                    raise dbus.exceptions.DBusException(
                        f"Unknown output: {connector}",
                        name="org.freedesktop.DBus.Error.InvalidArgs"
                    )

                if not re.fullmatch(r"\d+x\d+", mode_id):
                    raise dbus.exceptions.DBusException(
                        f"Invalid mode: {mode_id}",
                        name="org.freedesktop.DBus.Error.InvalidArgs"
                    )

                width, height = map(int, mode_id.split("x"))

                if (width, height) not in monitor_modes(
                    current[connector]
                ):
                    raise dbus.exceptions.DBusException(
                        f"Unavailable mode: {mode_id}",
                        name="org.freedesktop.DBus.Error.InvalidArgs"
                    )

                # Preserve existing HiDPI scaling.
                existing_scale = current[connector]["scale"]

                requests.append((
                    connector,
                    width,
                    height,
                    int(x),
                    int(y),
                    existing_scale
                ))

        # Method 0 validates without applying changes.
        if int(method) == 0:
            return

        # Existing profile manager owns multi-monitor layouts.
        if len(current) != 1 or len(requests) != 1:
            raise dbus.exceptions.DBusException(
                "Multi-monitor configuration is managed separately",
                name="org.freedesktop.DBus.Error.NotSupported"
            )

        for connector, width, height, x, y, scale in requests:

            command = (
                'hl.monitor({'
                f'output="{connector}",'
                f'mode="{width}x{height}",'
                f'position="{x}x{y}",'
                f'scale={scale}'
                '})'
            )

            result = hyprctl("eval", command)
            print(result, flush=True)

            deadline = time.monotonic() + 4

            while time.monotonic() < deadline:
                actual = next(
                    (
                        m for m in monitors()
                        if m["name"] == connector
                    ),
                    None
                )

                if actual and (
                    actual["width"] == width
                    and actual["height"] == height
                ):
                    print(
                        f"Verified {connector}: "
                        f"{width}x{height}",
                        flush=True
                    )
                    break

                time.sleep(0.1)

            else:
                raise dbus.exceptions.DBusException(
                    "Hyprland did not apply requested resolution",
                    name="org.freedesktop.DBus.Error.Failed"
                )

        self.serial += 1
        self.MonitorsChanged()

    @dbus.service.signal(BUS, signature="")
    def MonitorsChanged(self):
        pass

    def poll(self):
        try:
            state = [
                (
                    m["name"], m["width"], m["height"],
                    m["x"], m["y"], m["scale"]
                )
                for m in monitors()
            ]

            if self.previous_state is not None:
                if state != self.previous_state:
                    self.serial += 1
                    self.MonitorsChanged()

            self.previous_state = state

        except Exception as error:
            print(f"Monitor poll: {error}", flush=True)

        return True


dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)

bus = dbus.SessionBus()
name = dbus.service.BusName(
    BUS, bus=bus, do_not_queue=True
)

bridge = DisplayBridge(name)

GLib.timeout_add(200, bridge.poll)

print("Functional display bridge listening", flush=True)
GLib.MainLoop().run()
