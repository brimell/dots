local d = hl.dsp
local bind = hl.bind

local function app(key, command)
    bind(key, d.exec_cmd(command))
end

-- Applications
app("ALT + Return", "kitty")
app("ALT + V", "code")
app("ALT + B", "firefox")
app("ALT + E", "thunar")

-- Layout
bind("ALT + slash", d.layout("togglesplit"))
bind("ALT + comma", d.group.toggle())
bind("ALT + F", d.window.fullscreen())
bind("ALT + SHIFT + F", d.window.float({action = "toggle"}))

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

hl.define_submap("service", function()
    local function once(key, action)
        bind(key, function()
            hl.dispatch(action)
            hl.dispatch(d.submap("reset"))
        end)
    end

    once("Escape", d.reload_config())
    once("F", d.window.float({action = "toggle"}))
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
    local function launch(key, command)
        bind(key, function()
            hl.dispatch(d.exec_cmd(command))
            hl.dispatch(d.submap("reset"))
        end)
    end

    bind("Escape", d.submap("reset"))
    launch("B", "firefox")
    launch("E", "thunar")
    launch("S", "spotify")
    launch("L", "darktable")
    launch("R", "davinci-resolve")
end)

-- Window management mode
bind("ALT + SHIFT + A", d.submap("window"))

hl.define_submap("window", function()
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
    bind("T", d.window.float({action = "disable"}))
    bind("A", d.group.toggle())
    bind("F", d.window.float({action = "toggle"}))
end)

-- Linux-specific shortcuts
app("ALT + SPACE", "rofi -show drun")
app("SUPER + L", "hyprlock")
app("SUPER + N", "swaync-client -t")
app("SUPER + SHIFT + V",
    "cliphist list | rofi -dmenu | cliphist decode | wl-copy")
app("SUPER + SHIFT + S",
    'grim -g "$(slurp)" - | swappy -f -')

bind("SUPER + Q", d.window.close())

bind("ALT + mouse:272", d.window.drag(), {mouse = true})
bind("ALT + mouse:273", d.window.resize(), {mouse = true})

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


-- Theme management
hl.bind("SUPER + SHIFT + T",
    hl.dsp.exec_cmd("~/.local/bin/dots-theme"))

hl.bind("SUPER + SHIFT + W",
    hl.dsp.exec_cmd("~/.local/bin/dots-wallpaper"))
