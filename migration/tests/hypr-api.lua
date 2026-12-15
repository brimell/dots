-- Actual compositor API validation in --verify-config; all command execution disabled.
hl.exec_cmd = function() end
local config = assert(os.getenv('XDG_CONFIG_HOME'))
package.path = package.path .. ';' .. config .. '/hypr/?.lua'
local callbacks, bindings, values, scope = {}, {}, {}, 'reset'
local bind, unbind, define_submap, configure, on = hl.bind, hl.unbind, hl.define_submap, hl.config, hl.on
hl.bind = function(combo, action, opts)
    bindings[#bindings + 1] = {combo = combo, scope = scope, opts = opts or {}}
    return bind(combo, action, opts)
end
hl.unbind = function(combo)
    for i = #bindings, 1, -1 do
        if bindings[i].combo == combo then table.remove(bindings, i) end
    end
    return unbind(combo)
end
hl.define_submap = function(name, fn)
    local previous = scope
    return define_submap(name, function() scope = name; fn(); scope = previous end)
end
local function merge(dest, src)
    for k, v in pairs(src) do
        if type(v) == 'table' then
            dest[k] = type(dest[k]) == 'table' and dest[k] or {}
            merge(dest[k], v)
        else dest[k] = v end
    end
end
hl.config = function(t) merge(values, t); return configure(t) end
hl.on = function(event, fn)
    callbacks[event] = callbacks[event] or {}
    table.insert(callbacks[event], fn)
    return on(event, fn)
end
-- A selected workflow must not supersede personal policy.
local searchpath = package.searchpath
package.searchpath = function(name, path)
    if name == 'lua_state.workflows' then return 'workflow-test' end
    return searchpath(name, path)
end
local workflow_loaded = false
package.preload['lua_state.workflows'] = function()
    workflow_loaded = true
    hl.config({input = {sensitivity = -0.5, accel_profile = 'flat'},
        general = {col = {active_border = 'rgba(ff00ffff)', inactive_border = 'rgba(ff00ffff)'}}})
    hl.bind('SUPER + L', hl.dsp.exec_cmd('hyprlock'))
    return {}
end
if os.getenv('HYDE_TEST_DIRECT') == '1' then
    dofile(assert(os.getenv('XDG_DATA_HOME')) .. '/hypr/hyde.lua')
else
    dofile(config .. '/hypr/hyprland.lua')
end
assert(workflow_loaded, 'workflow fixture was not loaded')
local function policy()
    assert(values.input.sensitivity == 0.4)
    assert(values.input.accel_profile == 'adaptive')
    assert(values.input.natural_scroll == false)
    assert(values.input.touchpad.natural_scroll == false)
    assert(values.general.col.active_border == 'rgba(00000000)')
    assert(values.general.col.inactive_border == 'rgba(343B4655)')
end
policy()
-- Model SDDM's PATH without shell rc files. User module must make both deployed
-- startup launchers resolvable, preserve system commands and avoid reload growth.
local path = assert(os.getenv('PATH'))
local local_bin = assert(os.getenv('HOME')) .. '/.local/bin'
local count = 0
for entry in (path .. ':'):gmatch('([^:]*):') do
    if entry == local_bin then count = count + 1 end
end
assert(count == 1, 'personal launcher path missing or duplicated')
require('personal').session_path()
assert(os.getenv('PATH') == path, 'session path grows on reload')
for _, executable in ipairs({'hyde-shell', 'dots-parallels-session'}) do
    local file = assert(io.open(local_bin .. '/' .. executable, 'r'), executable .. ' not deployed')
    file:close()
end
assert(hyde.config.start.systemd_share_picker:match('%f[%w]PATH%f[%W]'), 'service PATH not imported')
local keys, counts = {}, {}
for _, b in ipairs(bindings) do
    local key = b.scope .. ':' .. hyde.binds.canonicalize(b.combo)
    assert(not keys[key], 'duplicate binding: ' .. key)
    keys[key] = true
    counts[b.scope] = (counts[b.scope] or 0) + 1
end
assert(not keys['reset:SUPER + L'], 'manual screen lock remains')
assert(keys['reset:SUPER + B'], 'browser bind absent')
assert(counts.service and counts.apps and counts.window, 'personal submaps absent')
-- Reproduce generated theme settings arriving before the config.reloaded signal.
hl.config({general = {col = {active_border = 'rgba(ff00ffff)'}}})
-- Invoke only personal policy callback; upstream callbacks can execute commands.
require('personal').appearance()
policy()
print('Personal policy, workflow precedence, bindings, submaps and compositor API checks passed')
