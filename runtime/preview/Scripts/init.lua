-- Byzantine animation preview: hotkeys that place preview units at the mouse cursor, so the author
-- can watch the animations in any game or in the Map Editor without recruiting anything.
--   F9  : 5 Hoplites (stock Pikemen) for you
--   F10 : 5 Vanguards (stock Bedouin Skirmishers) for you
--   F11 : 5 enemy Hoplites (Pikemen) for another player, to fight
-- Everything but the picture is the stock unit. Local test builds only.

local GROUP_SIZE = 5
local SPACING = 3 -- local tiles between the placed units
local keySubscription = nil

local function tell(text)
    print("ByzantinePreview: " .. text)
    pcall(function() Net_SendIngameChatLocal(text) end)
end

local function placeGroup(owner, chimp, label)
    if not Player_IsCursorInGame() then
        tell("Move the mouse over the map first.")
        return
    end
    local cursor = Player_GetMousePosition()
    local x, y = cursor.X, cursor.Y
    for i = 0, GROUP_SIZE - 1 do
        Unit_CreateLocal(owner, owner, x + (i % 3) * SPACING, y + math.floor(i / 3) * SPACING, 8, chimp)
    end
    tell("Placed " .. GROUP_SIZE .. " " .. label .. ".")
end

local function onKeyDown(eventArgs)
    if eventArgs.Phase == eEventHookPhase.Pre then
        return
    end
    local key = eventArgs.Key
    local me = Player_GetLocalId()
    if key == eKeyCode.F9 then
        placeGroup(me, eChimps.CHIMP_TYPE_PIKEMAN, "Hoplites (Pikemen)")
    elseif key == eKeyCode.F10 then
        placeGroup(me, eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER, "Vanguards (Bedouin Skirmishers)")
    elseif key == eKeyCode.F11 then
        local enemy = (me == 2) and 1 or 2
        placeGroup(enemy, eChimps.CHIMP_TYPE_PIKEMAN, "enemy Hoplites (Pikemen) for player " .. enemy)
    end
end

local function listen()
    if keySubscription ~= nil then
        return
    end
    keySubscription = Hooks:GetHook("OnKeyDown"):Subscribe(onKeyDown)
    print("ByzantinePreview: F9 Hoplites, F10 Vanguards, F11 enemy Hoplites, placed at the mouse cursor.")
end

function mod_init()
    listen()
end

function mod_load(isEditor)
    listen()
end

function mod_unload()
    if keySubscription ~= nil then
        pcall(function() keySubscription:Dispose() end)
        keySubscription = nil
    end
end
