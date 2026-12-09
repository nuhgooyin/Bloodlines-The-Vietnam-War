-- Indochina map: start date, map scale and menu camera
NDefines.NGame.START_DATE = "1954.7.22.12"
NDefines.NGame.END_DATE = "1980.1.1.1"
NDefines.NGame.HANDS_OFF_START_TAG = "VIN"
NDefines.NGame.MAP_SCALE_PIXEL_TO_KM = 1.140			-- one pixel of this map is about 1.14 km (base game: 7.114)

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
