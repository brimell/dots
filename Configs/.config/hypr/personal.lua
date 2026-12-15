-- Personal configuration recovered non-destructively from the Arch VM, 2026-12-15.
-- Keep HyDE's defaults and generated themes; apply user policy after selected workflows.
local M = {}

-- BEGIN AUTOMATIC APPLICATION PREFERENCES
local application_preferences = {
}
-- END AUTOMATIC APPLICATION PREFERENCES

local function is_dialogue(window)
    local title = (window.title or ""):lower()

    for _, phrase in ipairs({
        "are you sure", "confirm", "quit", "delete",
        "save", "file destination", "bitwarden", "leave site"
    }) do
        if title:find(phrase, 1, true) then
            return true
        end
    end

    return false
end

local function save_application_preferences()
    local path = os.getenv("HOME") .. "/.config/hypr/personal.lua"
    local file = assert(io.open(path, "r"))
    local source = file:read("*a")
    file:close()

    local keys = {}

    for class in pairs(application_preferences) do
        keys[#keys + 1] = class
    end

    table.sort(keys)

    local lines = {
        "-- BEGIN AUTOMATIC APPLICATION PREFERENCES",
        "local application_preferences = {"
    }

    for _, class in ipairs(keys) do
        lines[#lines + 1] = string.format(
            "    [%q] = %s,",
            class,
            tostring(application_preferences[class])
        )
    end

    lines[#lines + 1] = "}"
    lines[#lines + 1] =
        "-- END AUTOMATIC APPLICATION PREFERENCES"

    local replacement = table.concat(lines, "\n")

    local updated, count = source:gsub(
        "%-%- BEGIN AUTOMATIC APPLICATION PREFERENCES.-"
        .. "%-%- END AUTOMATIC APPLICATION PREFERENCES",
        function() return replacement end
    )

    if count ~= 1 or updated == source then
        return
    end

    local temporary = path .. ".tmp"
    local output = assert(io.open(temporary, "w"))
    assert(output:write(updated))
    assert(output:close())
    assert(os.rename(temporary, path))
end

local function remember_float(action)
    return function()
        local window = hl.get_active_window()
        if not window then return end

        local class = window.initialClass or window.class
        local dialogue = is_dialogue(window)

        local desired

        if action == "toggle" then
            desired = not window.floating
        else
            desired = action == "enable"
        end

        hl.dispatch(hl.dsp.window.float({
            action = desired and "enable" or "disable"
        }))

        if not dialogue and class and class ~= "" then
            application_preferences[class] = desired
            save_application_preferences()
        end
    end
end

local function restore_application_preference(window)
    if not window or is_dialogue(window) then return end

    local class = window.initialClass or window.class
    local desired = application_preferences[class]

    if desired == nil or window.floating == desired then
        return
    end

    hl.dispatch(hl.dsp.window.float({
        action = desired and "enable" or "disable",
        window = window
    }))
end

hl.on("window.open", restore_application_preference)


-- Display managers need not source shell rc files. HyDE and personal launchers
-- are deployed here, so establish their command path before startup callbacks.
function M.session_path()
    local home = os.getenv("HOME")
    if not home or home == "" then return end
    local local_bin = home .. "/.local/bin"
    local current = os.getenv("PATH") or ""
    local present = false
    for entry in (current .. ":"):gmatch("([^:]*):") do
        if entry == local_bin then present = true; break end
    end
    if not present then
        hl.env("PATH", local_bin .. (current == "" and "" or ":" .. current))
    end
end
M.session_path()
-- Make services started through the user manager see the same launcher path.
for _, key in ipairs({"dbus_share_picker", "systemd_share_picker"}) do
    local command = hyde.config.start[key]
    if type(command) == "string" and not command:match("%f[%w]PATH%f[%W]") then
        hyde.config.start[key] = command .. " PATH"
    end
end
local function personal_close()
    local window = hl.get_active_window()
    if window and (window.class or ""):lower():match("^steam") then
        -- Hide the Steam client without terminating it; SUPER+S recalls the scratchpad.
        hl.dispatch(hl.dsp.window.move({workspace = "special", follow = false}))
    else
        hl.dispatch(hl.dsp.window.close())
    end
end
local function personal_bind(combo, action, opts)
    -- Flags and spelling can differ upstream. Remove every registered variant first.
    local canonical = hyde.binds.canonicalize(combo)
    for id, registered in pairs(hyde.binds._active) do
        if hyde.binds.canonicalize(registered) == canonical then
            hl.unbind(registered)
            hyde.binds._active[id] = nil
        end
    end
    hl.unbind(combo)
    hl.bind(combo, action, opts)
end
local bindings_installed = false
function M.bindings()
    if bindings_installed then return end
    bindings_installed = true
    -- Remove only the manual lock shortcut and stale Alt-tab switcher release handlers.
    for _, combo in ipairs({"SUPER + L", "ALT + ALT_R", "ALT + ALT_L"}) do
        personal_bind(combo, function() end)
        hl.unbind(combo)
    end
local d = hl.dsp
local bind = personal_bind

local function app(key, command)
    bind(key, d.exec_cmd(command))
end

-- Applications
app("ALT + Return", "kitty")
app("ALT + V", "code")
app("ALT + B", "flatpak run com.vivaldi.Vivaldi")
app("ALT + E", "thunar")

-- Layout
bind("ALT + slash", d.layout("togglesplit"))
bind("ALT + comma", d.group.toggle())
bind("ALT + F", d.window.fullscreen())
bind("ALT + SHIFT + F", remember_float("toggle"))
bind("SUPER + W", remember_float("toggle"), {
    description = "[Window Management] Toggle and remember floating"
})

-- Directional navigation
local directions = {
    H = "left",
    J = "down",
    K = "up",
    L = "right"
}

for key, direction in pairs(directions) do
    bind("ALT + " .. key,
        d.focus({direction = direction}))
    bind("ALT + SHIFT + " .. key,
        d.window.move({direction = direction}))
end

-- Resizing
local function resize(x, y)
    return d.window.resize({
        x = x, y = y, relative = true
    })
end

bind("ALT + SHIFT + minus", resize(-50, 0))
bind("ALT + SHIFT + equal", resize(50, 0))

-- Numbered workspaces
for i = 1, 9 do
    bind("ALT + " .. i,
        d.focus({workspace = i}))
    bind("ALT + SHIFT + " .. i,
        d.window.move({workspace = i, follow = true}))
end

-- Named workspaces
for _, key in ipairs({"Q", "W", "S", "C", "T", "R"}) do
    local workspace = "name:" .. key
    bind("ALT + " .. key,
        d.focus({workspace = workspace}))
    bind("ALT + SHIFT + " .. key,
        d.window.move({workspace = workspace, follow = true}))
end

-- Persistent workspaces
for i = 1, 5 do
    hl.workspace_rule({
        workspace = tostring(i),
        persistent = true
    })
end

for _, name in ipairs({"C", "W", "S", "T", "R"}) do
    hl.workspace_rule({
        workspace = "name:" .. name,
        persistent = true
    })
end

-- Window and workspace history
bind("ALT + CTRL + J",
    d.window.cycle_next({next = false}))
bind("ALT + CTRL + K",
    d.window.cycle_next())
bind("ALT + CTRL + F",
    d.focus({last = true}))
bind("ALT + Tab",
    d.focus({workspace = "previous"}))
bind("ALT + SHIFT + Tab",
    d.workspace.move({monitor = "+1"}))

-- Service mode
bind("ALT + SHIFT + semicolon", d.submap("service"))

local old_dedup = hyde.binds.dedup
hyde.binds.dedup = false
hl.define_submap("service", function()
    local bind = hl.bind
    local function once(key, action)
        bind(key, function()
            hl.dispatch(action)
            hl.dispatch(d.submap("reset"))
        end)
    end

    once("Escape", d.reload_config())
    bind("F", function()
        remember_float("toggle")()
        hl.dispatch(d.submap("reset"))
    end)
    once("R", d.layout("togglesplit"))
    once("B", d.layout("splitratio 1 exact"))

    bind("BackSpace", function()
        local active = hl.get_active_window()
        local workspace = hl.get_active_workspace()

        if active and workspace then
            for _, window in pairs(hl.get_windows()) do
                if window.address ~= active.address
                    and window.workspace
                    and window.workspace.id == workspace.id then
                    hl.dispatch(d.window.close({window = window}))
                end
            end
        end

        hl.dispatch(d.submap("reset"))
    end)

    for key, direction in pairs({
        H = "l", J = "d", K = "u", L = "r"
    }) do
        once("ALT + SHIFT + " .. key,
            d.window.move({into_group = direction}))
    end
end)

-- Application mode
bind("ALT + A", d.submap("apps"))

hl.define_submap("apps", function()
    local bind = hl.bind
    local function launch(key, command)
        bind(key, function()
            hl.dispatch(d.exec_cmd(command))
            hl.dispatch(d.submap("reset"))
        end)
    end

    bind("Escape", d.submap("reset"))
    launch("B", "flatpak run com.vivaldi.Vivaldi")
    launch("E", "thunar")
    launch("S", "spotify")
    launch("L", "darktable")
    launch("R", "davinci-resolve")
end)

-- Window management mode
bind("ALT + SHIFT + A", d.submap("window"))

hl.define_submap("window", function()
    local bind = hl.bind
    bind("Escape", d.submap("reset"))
    bind("Return", d.submap("reset"))

    for key, delta in pairs({
        H = {-1, 0},
        L = {1, 0},
        J = {0, 1},
        K = {0, -1}
    }) do
        bind(key,
            resize(delta[1] * 50, delta[2] * 50),
            {repeating = true})
        bind("SHIFT + " .. key,
            resize(delta[1] * 10, delta[2] * 10),
            {repeating = true})
    end

    bind("B", d.layout("splitratio 1 exact"))
    bind("R", d.layout("togglesplit"))
    bind("T", remember_float("disable"))
    bind("A", d.group.toggle())
    bind("F", remember_float("toggle"))
end)

hyde.binds.dedup = old_dedup

-- Linux-specific shortcuts
app("SUPER + SPACE", "rofi -show drun")
-- SUPER+L intentionally has no action; automatic locking remains upstream.
app("SUPER + N", "swaync-client -t")
app("SUPER + SHIFT + V",
    "cliphist list | rofi -dmenu | cliphist decode | wl-copy")
app("SUPER + SHIFT + S",
    'grim -g "$(slurp)" - | swappy -f -')

bind("SUPER + Q", personal_close)

bind("ALT + mouse:272", d.window.drag(), {mouse = true})
bind("ALT + mouse:273", d.window.resize(), {mouse = true})


    bind("SUPER + TAB", d.group.next())
    app("SUPER + B", "flatpak run com.vivaldi.Vivaldi")
    bind("ALT + F4", personal_close)
    app("SUPER + BackSpace", hyde.sh.session.logout.launcher())
    app("CTRL + Escape", "hyde-shell waybar --hide")
    app("SUPER + SHIFT + D", hyde.sh.menu.wallbash())
    bind("SUPER + ALT + S", d.window.move({workspace = "special", follow = false}))
    bind("XF86KbdBrightnessUp", d.exec_cmd("dots-kbdlight +"), {locked = true})
    bind("XF86KbdBrightnessDown", d.exec_cmd("dots-kbdlight -"), {locked = true})
    bind("switch:on:Lid Switch", d.exec_cmd("systemctl suspend"), {locked = true})
-- Theme management
bind("SUPER + SHIFT + T",
    hl.dsp.exec_cmd(hyde.sh.menu.themes()))

bind("SUPER + SHIFT + W",
    hl.dsp.exec_cmd(hyde.sh.menu.wallpapers()))

end
function M.rules()
-- AeroSpace gaps
hl.config({
    general = {
        gaps_in = 4,
        gaps_out = {top = 0, right = 5, bottom = 0, left = 5}
    }
})

-- Float applications by default
hl.window_rule({
    name = "aerospace-default-floating",
    match = {class = ".*"},
    float = true
})

-- Explicitly tiled applications
hl.window_rule({
    name = "aerospace-tiled-applications",
    match = {
        class = "(?i)^(firefox|vivaldi.*|google-chrome.*|chromium|code.*|cursor|zed|teams.*|kitty)$"
    },
    float = false
})

hl.window_rule({
    name = "aerospace-coding-workspace",
    match = {class = "(?i)^code.*$"},
    workspace = "name:C",
    float = false
})

hl.window_rule({
    name = "aerospace-music-workspace",
    match = {class = "(?i)^spotify$"},
    workspace = "name:S",
    float = false
})

hl.window_rule({
    name = "aerospace-floating-dialogues",
    match = {
        title = "(?i).*(Are you sure|Confirm|Quit|Delete|Save|File Destination|Bitwarden|Leave site).*"
    },
    float = true
})



end
function M.appearance()
    hl.config({
        general = {border_size = 1, col = {
            active_border = "rgba(00000000)", inactive_border = "rgba(343B4655)",
            nogroup_border_active = "rgba(00000000)", nogroup_border = "rgba(343B4655)"
        }},
        group = {col = {
            border_active = "rgba(00000000)", border_inactive = "rgba(343B4655)",
            border_locked_active = "rgba(00000000)", border_locked_inactive = "rgba(343B4655)"
        }},
        input = {sensitivity = 0.0, accel_profile = "custom 0.0809 0.000000 0.020444 0.045279 0.074508 0.108138 0.146173 0.188617 0.235477 0.286757 0.342462 0.402598 0.467168 0.536178 0.609634 0.687540 0.769901 0.856722 0.948009 1.043766 1.143998 1.248710 1.357908 1.471596 1.589779 1.712463 1.839651 1.971351 2.107565 2.248300 2.393561 2.543351 2.697677 2.856544 3.019956 3.187918 3.360436 3.537515 3.719159 3.905373 4.096163 4.291533 4.491489 4.696036 4.905178 5.118921 5.337269 5.560228 5.787802 6.019998 6.256818 6.498270 6.744357 6.995085 7.250458 7.510482 7.775162 8.044503 8.318509 8.597187 8.880540 9.168573 9.461293 9.758703 10.058410", natural_scroll = false,
            touchpad = {natural_scroll = false}},
        decoration = {rounding = 10, rounding_power = 2, active_opacity = 1, inactive_opacity = 1,
            shadow = {enabled = true, range = 4, render_power = 3, color = "rgba(1a1a1aee)"},
            blur = {enabled = true, size = 3, passes = 1, vibrancy = 0.1696}},
    })
end
M.appearance()
local finalised = false
function M.finalise()
    if finalised then return end
    finalised = true
    require("personal-animations")
    M.appearance()
    M.bindings()
    M.rules()
    if hyde.binds._write_commands_cache then hyde.binds._write_commands_cache() end
end
hl.on("config.reloaded", M.appearance)
hl.on("hyprland.start", M.appearance)
hl.on("hyprland.start", function() hl.exec_cmd("dots-parallels-session") end)
return M
