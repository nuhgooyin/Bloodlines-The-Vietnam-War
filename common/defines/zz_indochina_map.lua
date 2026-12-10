-- Indochina map: start date, map scale and menu camera
NDefines.NGame.START_DATE = "1954.7.22.12"
NDefines.NGame.END_DATE = "1980.1.1.1"
NDefines.NGame.HANDS_OFF_START_TAG = "VIN"
NDefines.NGame.MAP_SCALE_PIXEL_TO_KM = 1.140			-- one pixel of this map is about 1.14 km (base game: 7.114)

-- Supply reach falls off per province crossed. The provinces here are about the base game's size in pixels but only about
-- 14 km across, so the per-province falloff is scaled by 1.817 to keep each supply hub's reach on
-- the map what it was with 25 km provinces.
NDefines.NSupply.CAPITAL_STARTING_PENALTY_PER_PROVINCE = 0.2752		-- base game 0.5
NDefines.NSupply.CAPITAL_ADDED_PENALTY_PER_PROVINCE = 0.6606		-- base game 1.2
NDefines.NSupply.NODE_STARTING_PENALTY_PER_PROVINCE = 0.2752		-- base game 0.5
NDefines.NSupply.NODE_ADDED_PENALTY_PER_PROVINCE = 0.3853		-- base game 0.7
NDefines.NSupply.NAVAL_BASE_STARTING_PENALTY_PER_PROVINCE = 0.4624		-- base game 0.84
NDefines.NSupply.NAVAL_BASE_ADDED_PENALTY_PER_PROVINCE = 0.6055		-- base game 1.1
NDefines.NSupply.FLOATING_HARBOR_STARTING_PENALTY_PER_PROVINCE = 0.4404		-- base game 0.8
NDefines.NSupply.FLOATING_HARBOR_ADDED_PENALTY_PER_PROVINCE = 0.4404		-- base game 0.8
NDefines.NSupply.SUPPLY_FLOW_DIST_LOGISTICS_FALLOFF_K = 0.7156		-- base game 1.3
NDefines.NSupply.SUPPLY_FLOW_DIST_LOGISTICS_FALLOFF_MIDPOINT = 4.1782		-- base game 2.3
NDefines.NSupply.NUM_RAILWAYS_TRAIN_FACTOR = 0.0165		-- base game 0.03

-- The units are brigades and regiments, about a third of a division: commanders lead 3 times as many, and the stacking
-- penalty in a battle starts at 3 times as many units, so the same number of battalions behaves as with divisions.
NDefines.NMilitary.CORPS_COMMANDER_DIVISIONS_CAP = 72		-- base game 24
NDefines.NMilitary.FIELD_MARSHAL_DIVISIONS_CAP = 72		-- base game 24
NDefines.NMilitary.COMBAT_STACKING_START = 15		-- base game 5
NDefines.NMilitary.COMBAT_STACKING_EXTRA = 9		-- base game 3

-- The map is only 1792 px wide and wraps horizontally: keep the camera low enough that it is never seen twice,
-- and point the main-menu camera at Indochina. Guarded so a renamed table can never break the defines.
if NDefines_Graphics ~= nil and NDefines_Graphics.NFrontend ~= nil then
	local f = NDefines_Graphics.NFrontend
	f.CAMERA_MAX_HEIGHT = 1250.0
	f.CAMERA_LOOKAT_X = 883.9
	f.CAMERA_LOOKAT_Z = 935.7
	f.CAMERA_START_X = 883.9
	f.CAMERA_START_Y = 520.0
	f.CAMERA_START_Z = 825.7
	f.CAMERA_END_X = 883.9
	f.CAMERA_END_Y = 600.0
	f.CAMERA_END_Z = 825.7
	f.FRONTEND_POS_X = 883.9
	f.FRONTEND_POS_Y = 600.0
	f.FRONTEND_POS_Z = 825.7
	f.FRONTEND_LOOK_X = 883.9
	f.FRONTEND_LOOK_Z = 935.7
	f.MP_OPTIONS_POS_X = 883.9
	f.MP_OPTIONS_POS_Y = 620.0
	f.MP_OPTIONS_POS_Z = 825.7
	f.MP_OPTIONS_LOOK_X = 883.9
	f.MP_OPTIONS_LOOK_Z = 935.7
end
