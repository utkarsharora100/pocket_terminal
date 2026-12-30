#include "solomon_collection.h"
#include <string.h>
extern const lv_image_dsc_t sol_a_tape;
extern const lv_image_dsc_t sol_a_tape_thumb;
extern const lv_image_dsc_t sol_a_radio;
extern const lv_image_dsc_t sol_a_radio_thumb;
extern const lv_image_dsc_t sol_a_scope;
extern const lv_image_dsc_t sol_a_scope_thumb;
extern const lv_image_dsc_t sol_a_terminal;
extern const lv_image_dsc_t sol_a_terminal_thumb;
extern const lv_image_dsc_t sol_a_robot;
extern const lv_image_dsc_t sol_a_robot_thumb;
extern const lv_image_dsc_t sol_a_disk;
extern const lv_image_dsc_t sol_a_disk_thumb;
extern const lv_image_dsc_t sol_a_printer;
extern const lv_image_dsc_t sol_a_printer_thumb;
extern const lv_image_dsc_t sol_a_modem;
extern const lv_image_dsc_t sol_a_modem_thumb;
extern const lv_image_dsc_t sol_a_fan;
extern const lv_image_dsc_t sol_a_fan_thumb;
extern const lv_image_dsc_t sol_a_battery;
extern const lv_image_dsc_t sol_a_battery_thumb;
extern const lv_image_dsc_t sol_a_cpu;
extern const lv_image_dsc_t sol_a_cpu_thumb;
extern const lv_image_dsc_t sol_a_tuner;
extern const lv_image_dsc_t sol_a_tuner_thumb;
extern const lv_image_dsc_t sol_a_patchbay;
extern const lv_image_dsc_t sol_a_patchbay_thumb;
extern const lv_image_dsc_t sol_a_meter;
extern const lv_image_dsc_t sol_a_meter_thumb;
extern const lv_image_dsc_t sol_a_lathe;
extern const lv_image_dsc_t sol_a_lathe_thumb;
extern const lv_image_dsc_t sol_a_welder;
extern const lv_image_dsc_t sol_a_welder_thumb;
extern const lv_image_dsc_t sol_a_camera;
extern const lv_image_dsc_t sol_a_camera_thumb;
extern const lv_image_dsc_t sol_a_switch;
extern const lv_image_dsc_t sol_a_switch_thumb;
extern const lv_image_dsc_t sol_a_server;
extern const lv_image_dsc_t sol_a_server_thumb;
extern const lv_image_dsc_t sol_a_clock;
extern const lv_image_dsc_t sol_a_clock_thumb;
extern const lv_image_dsc_t sol_a_pump;
extern const lv_image_dsc_t sol_a_pump_thumb;
extern const lv_image_dsc_t sol_a_solar;
extern const lv_image_dsc_t sol_a_solar_thumb;
extern const lv_image_dsc_t sol_a_antenna;
extern const lv_image_dsc_t sol_a_antenna_thumb;
extern const lv_image_dsc_t sol_a_synth;
extern const lv_image_dsc_t sol_a_synth_thumb;
extern const lv_image_dsc_t sol_a_floppy;
extern const lv_image_dsc_t sol_a_floppy_thumb;
extern const lv_image_dsc_t sol_a_plotter;
extern const lv_image_dsc_t sol_a_plotter_thumb;
extern const lv_image_dsc_t sol_a_tool_wrench;
extern const lv_image_dsc_t sol_a_tool_wrench_thumb;
extern const lv_image_dsc_t sol_a_tool_spool;
extern const lv_image_dsc_t sol_a_tool_spool_thumb;
extern const lv_image_dsc_t sol_a_tool_toolbox;
extern const lv_image_dsc_t sol_a_tool_toolbox_thumb;
extern const lv_image_dsc_t sol_a_tool_solder;
extern const lv_image_dsc_t sol_a_tool_solder_thumb;
extern const lv_image_dsc_t sol_a_tool_microscope;
extern const lv_image_dsc_t sol_a_tool_microscope_thumb;
extern const lv_image_dsc_t sol_a_tool_lantern;
extern const lv_image_dsc_t sol_a_tool_lantern_thumb;
extern const lv_image_dsc_t sol_a_tool_drawer;
extern const lv_image_dsc_t sol_a_tool_drawer_thumb;
extern const lv_image_dsc_t sol_a_tool_books;
extern const lv_image_dsc_t sol_a_tool_books_thumb;
extern const lv_image_dsc_t sol_a_tool_mug;
extern const lv_image_dsc_t sol_a_tool_mug_thumb;
extern const lv_image_dsc_t sol_a_tool_plant;
extern const lv_image_dsc_t sol_a_tool_plant_thumb;
extern const lv_image_dsc_t sol_a_tool_cable;
extern const lv_image_dsc_t sol_a_tool_cable_thumb;
extern const lv_image_dsc_t sol_a_tool_plug;
extern const lv_image_dsc_t sol_a_tool_plug_thumb;
extern const lv_image_dsc_t sol_a_tool_fuse;
extern const lv_image_dsc_t sol_a_tool_fuse_thumb;
extern const lv_image_dsc_t sol_a_tool_chip;
extern const lv_image_dsc_t sol_a_tool_chip_thumb;
extern const lv_image_dsc_t sol_a_tool_diode;
extern const lv_image_dsc_t sol_a_tool_diode_thumb;
extern const lv_image_dsc_t sol_a_tool_resistor;
extern const lv_image_dsc_t sol_a_tool_resistor_thumb;
extern const lv_image_dsc_t sol_a_tool_capacitor;
extern const lv_image_dsc_t sol_a_tool_capacitor_thumb;
extern const lv_image_dsc_t sol_a_tool_badge;
extern const lv_image_dsc_t sol_a_tool_badge_thumb;
extern const lv_image_dsc_t sol_a_tool_envelope;
extern const lv_image_dsc_t sol_a_tool_envelope_thumb;
extern const lv_image_dsc_t sol_a_tool_archive;
extern const lv_image_dsc_t sol_a_tool_archive_thumb;
extern const lv_image_dsc_t sol_a_tool_key;
extern const lv_image_dsc_t sol_a_tool_key_thumb;
extern const lv_image_dsc_t sol_a_tool_lock;
extern const lv_image_dsc_t sol_a_tool_lock_thumb;
extern const lv_image_dsc_t sol_a_tool_map;
extern const lv_image_dsc_t sol_a_tool_map_thumb;
extern const lv_image_dsc_t sol_a_tool_checklist;
extern const lv_image_dsc_t sol_a_tool_checklist_thumb;
extern const lv_image_dsc_t sol_a_tool_gear;
extern const lv_image_dsc_t sol_a_tool_gear_thumb;
extern const lv_image_dsc_t sol_a_mugi_wave;
extern const lv_image_dsc_t sol_a_mugi_wave_thumb;
extern const lv_image_dsc_t sol_a_mugi_soldering;
extern const lv_image_dsc_t sol_a_mugi_soldering_thumb;
extern const lv_image_dsc_t sol_a_mugi_sleep;
extern const lv_image_dsc_t sol_a_mugi_sleep_thumb;
extern const lv_image_dsc_t sol_a_mugi_tea;
extern const lv_image_dsc_t sol_a_mugi_tea_thumb;
extern const lv_image_dsc_t sol_a_mugi_carrying;
extern const lv_image_dsc_t sol_a_mugi_carrying_thumb;
extern const lv_image_dsc_t sol_a_mugi_inspect;
extern const lv_image_dsc_t sol_a_mugi_inspect_thumb;
extern const lv_image_dsc_t sol_a_mugi_salute;
extern const lv_image_dsc_t sol_a_mugi_salute_thumb;
extern const lv_image_dsc_t sol_a_mugi_run;
extern const lv_image_dsc_t sol_a_mugi_run_thumb;
extern const lv_image_dsc_t sol_a_mugi_sitting;
extern const lv_image_dsc_t sol_a_mugi_sitting_thumb;
extern const lv_image_dsc_t sol_a_mugi_reading;
extern const lv_image_dsc_t sol_a_mugi_reading_thumb;
extern const lv_image_dsc_t sol_a_mugi_typing;
extern const lv_image_dsc_t sol_a_mugi_typing_thumb;
extern const lv_image_dsc_t sol_a_mugi_aerial;
extern const lv_image_dsc_t sol_a_mugi_aerial_thumb;
extern const lv_image_dsc_t sol_a_mugi_celebrate;
extern const lv_image_dsc_t sol_a_mugi_celebrate_thumb;
extern const lv_image_dsc_t sol_a_mugi_sad;
extern const lv_image_dsc_t sol_a_mugi_sad_thumb;
extern const lv_image_dsc_t sol_a_mugi_curious;
extern const lv_image_dsc_t sol_a_mugi_curious_thumb;
extern const lv_image_dsc_t sol_a_mugi_scan;
extern const lv_image_dsc_t sol_a_mugi_scan_thumb;
extern const lv_image_dsc_t sol_a_mugi_charging;
extern const lv_image_dsc_t sol_a_mugi_charging_thumb;
extern const lv_image_dsc_t sol_a_mugi_repair;
extern const lv_image_dsc_t sol_a_mugi_repair_thumb;
extern const lv_image_dsc_t sol_a_mugi_sweep;
extern const lv_image_dsc_t sol_a_mugi_sweep_thumb;
extern const lv_image_dsc_t sol_a_mugi_umbrella;
extern const lv_image_dsc_t sol_a_mugi_umbrella_thumb;
extern const lv_image_dsc_t sol_a_loc_workshop;
extern const lv_image_dsc_t sol_a_loc_workshop_thumb;
extern const lv_image_dsc_t sol_a_loc_rooftop;
extern const lv_image_dsc_t sol_a_loc_rooftop_thumb;
extern const lv_image_dsc_t sol_a_loc_mountain;
extern const lv_image_dsc_t sol_a_loc_mountain_thumb;
extern const lv_image_dsc_t sol_a_loc_station;
extern const lv_image_dsc_t sol_a_loc_station_thumb;
extern const lv_image_dsc_t sol_a_loc_coast;
extern const lv_image_dsc_t sol_a_loc_coast_thumb;
extern const lv_image_dsc_t sol_a_loc_forest;
extern const lv_image_dsc_t sol_a_loc_forest_thumb;
extern const lv_image_dsc_t sol_a_loc_street;
extern const lv_image_dsc_t sol_a_loc_street_thumb;
extern const lv_image_dsc_t sol_a_loc_library;
extern const lv_image_dsc_t sol_a_loc_library_thumb;
extern const lv_image_dsc_t sol_a_loc_booth;
extern const lv_image_dsc_t sol_a_loc_booth_thumb;
extern const lv_image_dsc_t sol_a_loc_greenhouse;
extern const lv_image_dsc_t sol_a_loc_greenhouse_thumb;
extern const lv_image_dsc_t sol_a_loc_datacenter;
extern const lv_image_dsc_t sol_a_loc_datacenter_thumb;
extern const lv_image_dsc_t sol_a_loc_dock;
extern const lv_image_dsc_t sol_a_loc_dock_thumb;
extern const lv_image_dsc_t sol_a_loc_bridge;
extern const lv_image_dsc_t sol_a_loc_bridge_thumb;
extern const lv_image_dsc_t sol_a_loc_observatory;
extern const lv_image_dsc_t sol_a_loc_observatory_thumb;
extern const lv_image_dsc_t sol_a_loc_alley;
extern const lv_image_dsc_t sol_a_loc_alley_thumb;
extern const lv_image_dsc_t sol_a_loc_night_house;
extern const lv_image_dsc_t sol_a_loc_night_house_thumb;
extern const lv_image_dsc_t sol_a_sig_success;
extern const lv_image_dsc_t sol_a_sig_success_thumb;
extern const lv_image_dsc_t sol_a_sig_fail;
extern const lv_image_dsc_t sol_a_sig_fail_thumb;
extern const lv_image_dsc_t sol_a_sig_pause;
extern const lv_image_dsc_t sol_a_sig_pause_thumb;
extern const lv_image_dsc_t sol_a_sig_pending;
extern const lv_image_dsc_t sol_a_sig_pending_thumb;
extern const lv_image_dsc_t sol_a_sig_sync;
extern const lv_image_dsc_t sol_a_sig_sync_thumb;
extern const lv_image_dsc_t sol_a_sig_upload;
extern const lv_image_dsc_t sol_a_sig_upload_thumb;
extern const lv_image_dsc_t sol_a_sig_download;
extern const lv_image_dsc_t sol_a_sig_download_thumb;
extern const lv_image_dsc_t sol_a_sig_wifi;
extern const lv_image_dsc_t sol_a_sig_wifi_thumb;
extern const lv_image_dsc_t sol_a_sig_bluetooth;
extern const lv_image_dsc_t sol_a_sig_bluetooth_thumb;
extern const lv_image_dsc_t sol_a_sig_stop;
extern const lv_image_dsc_t sol_a_sig_stop_thumb;
extern const lv_image_dsc_t sol_a_sig_shield;
extern const lv_image_dsc_t sol_a_sig_shield_thumb;
extern const lv_image_dsc_t sol_a_sig_alert;
extern const lv_image_dsc_t sol_a_sig_alert_thumb;
extern const lv_image_dsc_t sol_a_sig_input;
extern const lv_image_dsc_t sol_a_sig_input_thumb;
extern const lv_image_dsc_t sol_a_sig_search;
extern const lv_image_dsc_t sol_a_sig_search_thumb;
extern const lv_image_dsc_t sol_a_sig_power;
extern const lv_image_dsc_t sol_a_sig_power_thumb;
extern const lv_image_dsc_t sol_a_sig_heart;
extern const lv_image_dsc_t sol_a_sig_heart_thumb;
extern const lv_image_dsc_t sol_home_dawn;
extern const lv_image_dsc_t sol_home_day;
extern const lv_image_dsc_t sol_home_dusk;
extern const lv_image_dsc_t sol_home_night;
extern const lv_image_dsc_t sol_anim_reel_0;
extern const lv_image_dsc_t sol_anim_reel_1;
extern const lv_image_dsc_t sol_anim_reel_2;
extern const lv_image_dsc_t sol_anim_signal_0;
extern const lv_image_dsc_t sol_anim_signal_1;
extern const lv_image_dsc_t sol_anim_signal_2;
extern const lv_image_dsc_t sol_anim_trace_0;
extern const lv_image_dsc_t sol_anim_trace_1;
extern const lv_image_dsc_t sol_anim_trace_2;
extern const lv_image_dsc_t sol_anim_cursor_0;
extern const lv_image_dsc_t sol_anim_cursor_1;
extern const lv_image_dsc_t sol_anim_cursor_2;
extern const lv_image_dsc_t sol_anim_fan_0;
extern const lv_image_dsc_t sol_anim_fan_1;
extern const lv_image_dsc_t sol_anim_fan_2;
extern const lv_image_dsc_t sol_anim_transfer_0;
extern const lv_image_dsc_t sol_anim_transfer_1;
extern const lv_image_dsc_t sol_anim_transfer_2;
extern const lv_image_dsc_t sol_anim_charge_0;
extern const lv_image_dsc_t sol_anim_charge_1;
extern const lv_image_dsc_t sol_anim_charge_2;
extern const lv_image_dsc_t sol_anim_scan_0;
extern const lv_image_dsc_t sol_anim_scan_1;
extern const lv_image_dsc_t sol_anim_scan_2;
extern const lv_image_dsc_t sol_anim_working_0;
extern const lv_image_dsc_t sol_anim_working_1;
extern const lv_image_dsc_t sol_anim_working_2;
extern const lv_image_dsc_t sol_anim_success_0;
extern const lv_image_dsc_t sol_anim_success_1;
extern const lv_image_dsc_t sol_anim_success_2;
extern const lv_image_dsc_t sol_anim_error_0;
extern const lv_image_dsc_t sol_anim_error_1;
extern const lv_image_dsc_t sol_anim_error_2;
extern const lv_image_dsc_t sol_anim_stop_0;
extern const lv_image_dsc_t sol_anim_stop_1;
extern const lv_image_dsc_t sol_anim_stop_2;
extern const lv_image_dsc_t sol_anim_print_0;
extern const lv_image_dsc_t sol_anim_print_1;
extern const lv_image_dsc_t sol_anim_print_2;
extern const lv_image_dsc_t sol_anim_pulse_0;
extern const lv_image_dsc_t sol_anim_pulse_1;
extern const lv_image_dsc_t sol_anim_pulse_2;
static const sol_art_entry entries[]={
{"tape","reel",&sol_a_tape,&sol_a_tape_thumb},
{"radio","signal",&sol_a_radio,&sol_a_radio_thumb},
{"scope","trace",&sol_a_scope,&sol_a_scope_thumb},
{"terminal","cursor",&sol_a_terminal,&sol_a_terminal_thumb},
{"robot","working",&sol_a_robot,&sol_a_robot_thumb},
{"disk","transfer",&sol_a_disk,&sol_a_disk_thumb},
{"printer","print",&sol_a_printer,&sol_a_printer_thumb},
{"modem","signal",&sol_a_modem,&sol_a_modem_thumb},
{"fan","fan",&sol_a_fan,&sol_a_fan_thumb},
{"battery","charge",&sol_a_battery,&sol_a_battery_thumb},
{"cpu","working",&sol_a_cpu,&sol_a_cpu_thumb},
{"tuner","working",&sol_a_tuner,&sol_a_tuner_thumb},
{"patchbay","working",&sol_a_patchbay,&sol_a_patchbay_thumb},
{"meter","pulse",&sol_a_meter,&sol_a_meter_thumb},
{"lathe","working",&sol_a_lathe,&sol_a_lathe_thumb},
{"welder","working",&sol_a_welder,&sol_a_welder_thumb},
{"camera","scan",&sol_a_camera,&sol_a_camera_thumb},
{"switch","transfer",&sol_a_switch,&sol_a_switch_thumb},
{"server","transfer",&sol_a_server,&sol_a_server_thumb},
{"clock","pulse",&sol_a_clock,&sol_a_clock_thumb},
{"pump","working",&sol_a_pump,&sol_a_pump_thumb},
{"solar","charge",&sol_a_solar,&sol_a_solar_thumb},
{"antenna","signal",&sol_a_antenna,&sol_a_antenna_thumb},
{"synth","working",&sol_a_synth,&sol_a_synth_thumb},
{"floppy","transfer",&sol_a_floppy,&sol_a_floppy_thumb},
{"plotter","print",&sol_a_plotter,&sol_a_plotter_thumb},
{"tool_wrench","pulse",&sol_a_tool_wrench,&sol_a_tool_wrench_thumb},
{"tool_spool","pulse",&sol_a_tool_spool,&sol_a_tool_spool_thumb},
{"tool_toolbox","pulse",&sol_a_tool_toolbox,&sol_a_tool_toolbox_thumb},
{"tool_solder","pulse",&sol_a_tool_solder,&sol_a_tool_solder_thumb},
{"tool_microscope","pulse",&sol_a_tool_microscope,&sol_a_tool_microscope_thumb},
{"tool_lantern","pulse",&sol_a_tool_lantern,&sol_a_tool_lantern_thumb},
{"tool_drawer","pulse",&sol_a_tool_drawer,&sol_a_tool_drawer_thumb},
{"tool_books","pulse",&sol_a_tool_books,&sol_a_tool_books_thumb},
{"tool_mug","pulse",&sol_a_tool_mug,&sol_a_tool_mug_thumb},
{"tool_plant","pulse",&sol_a_tool_plant,&sol_a_tool_plant_thumb},
{"tool_cable","pulse",&sol_a_tool_cable,&sol_a_tool_cable_thumb},
{"tool_plug","pulse",&sol_a_tool_plug,&sol_a_tool_plug_thumb},
{"tool_fuse","pulse",&sol_a_tool_fuse,&sol_a_tool_fuse_thumb},
{"tool_chip","pulse",&sol_a_tool_chip,&sol_a_tool_chip_thumb},
{"tool_diode","pulse",&sol_a_tool_diode,&sol_a_tool_diode_thumb},
{"tool_resistor","pulse",&sol_a_tool_resistor,&sol_a_tool_resistor_thumb},
{"tool_capacitor","pulse",&sol_a_tool_capacitor,&sol_a_tool_capacitor_thumb},
{"tool_badge","pulse",&sol_a_tool_badge,&sol_a_tool_badge_thumb},
{"tool_envelope","pulse",&sol_a_tool_envelope,&sol_a_tool_envelope_thumb},
{"tool_archive","pulse",&sol_a_tool_archive,&sol_a_tool_archive_thumb},
{"tool_key","pulse",&sol_a_tool_key,&sol_a_tool_key_thumb},
{"tool_lock","pulse",&sol_a_tool_lock,&sol_a_tool_lock_thumb},
{"tool_map","pulse",&sol_a_tool_map,&sol_a_tool_map_thumb},
{"tool_checklist","pulse",&sol_a_tool_checklist,&sol_a_tool_checklist_thumb},
{"tool_gear","pulse",&sol_a_tool_gear,&sol_a_tool_gear_thumb},
{"mugi_wave","working",&sol_a_mugi_wave,&sol_a_mugi_wave_thumb},
{"mugi_soldering","working",&sol_a_mugi_soldering,&sol_a_mugi_soldering_thumb},
{"mugi_sleep","working",&sol_a_mugi_sleep,&sol_a_mugi_sleep_thumb},
{"mugi_tea","working",&sol_a_mugi_tea,&sol_a_mugi_tea_thumb},
{"mugi_carrying","working",&sol_a_mugi_carrying,&sol_a_mugi_carrying_thumb},
{"mugi_inspect","working",&sol_a_mugi_inspect,&sol_a_mugi_inspect_thumb},
{"mugi_salute","working",&sol_a_mugi_salute,&sol_a_mugi_salute_thumb},
{"mugi_run","working",&sol_a_mugi_run,&sol_a_mugi_run_thumb},
{"mugi_sitting","working",&sol_a_mugi_sitting,&sol_a_mugi_sitting_thumb},
{"mugi_reading","working",&sol_a_mugi_reading,&sol_a_mugi_reading_thumb},
{"mugi_typing","working",&sol_a_mugi_typing,&sol_a_mugi_typing_thumb},
{"mugi_aerial","working",&sol_a_mugi_aerial,&sol_a_mugi_aerial_thumb},
{"mugi_celebrate","working",&sol_a_mugi_celebrate,&sol_a_mugi_celebrate_thumb},
{"mugi_sad","working",&sol_a_mugi_sad,&sol_a_mugi_sad_thumb},
{"mugi_curious","working",&sol_a_mugi_curious,&sol_a_mugi_curious_thumb},
{"mugi_scan","working",&sol_a_mugi_scan,&sol_a_mugi_scan_thumb},
{"mugi_charging","working",&sol_a_mugi_charging,&sol_a_mugi_charging_thumb},
{"mugi_repair","working",&sol_a_mugi_repair,&sol_a_mugi_repair_thumb},
{"mugi_sweep","working",&sol_a_mugi_sweep,&sol_a_mugi_sweep_thumb},
{"mugi_umbrella","working",&sol_a_mugi_umbrella,&sol_a_mugi_umbrella_thumb},
{"loc_workshop","pulse",&sol_a_loc_workshop,&sol_a_loc_workshop_thumb},
{"loc_rooftop","pulse",&sol_a_loc_rooftop,&sol_a_loc_rooftop_thumb},
{"loc_mountain","pulse",&sol_a_loc_mountain,&sol_a_loc_mountain_thumb},
{"loc_station","pulse",&sol_a_loc_station,&sol_a_loc_station_thumb},
{"loc_coast","pulse",&sol_a_loc_coast,&sol_a_loc_coast_thumb},
{"loc_forest","pulse",&sol_a_loc_forest,&sol_a_loc_forest_thumb},
{"loc_street","pulse",&sol_a_loc_street,&sol_a_loc_street_thumb},
{"loc_library","pulse",&sol_a_loc_library,&sol_a_loc_library_thumb},
{"loc_booth","pulse",&sol_a_loc_booth,&sol_a_loc_booth_thumb},
{"loc_greenhouse","pulse",&sol_a_loc_greenhouse,&sol_a_loc_greenhouse_thumb},
{"loc_datacenter","pulse",&sol_a_loc_datacenter,&sol_a_loc_datacenter_thumb},
{"loc_dock","pulse",&sol_a_loc_dock,&sol_a_loc_dock_thumb},
{"loc_bridge","pulse",&sol_a_loc_bridge,&sol_a_loc_bridge_thumb},
{"loc_observatory","pulse",&sol_a_loc_observatory,&sol_a_loc_observatory_thumb},
{"loc_alley","pulse",&sol_a_loc_alley,&sol_a_loc_alley_thumb},
{"loc_night_house","pulse",&sol_a_loc_night_house,&sol_a_loc_night_house_thumb},
{"sig_success","pulse",&sol_a_sig_success,&sol_a_sig_success_thumb},
{"sig_fail","pulse",&sol_a_sig_fail,&sol_a_sig_fail_thumb},
{"sig_pause","pulse",&sol_a_sig_pause,&sol_a_sig_pause_thumb},
{"sig_pending","pulse",&sol_a_sig_pending,&sol_a_sig_pending_thumb},
{"sig_sync","pulse",&sol_a_sig_sync,&sol_a_sig_sync_thumb},
{"sig_upload","transfer",&sol_a_sig_upload,&sol_a_sig_upload_thumb},
{"sig_download","transfer",&sol_a_sig_download,&sol_a_sig_download_thumb},
{"sig_wifi","signal",&sol_a_sig_wifi,&sol_a_sig_wifi_thumb},
{"sig_bluetooth","signal",&sol_a_sig_bluetooth,&sol_a_sig_bluetooth_thumb},
{"sig_stop","pulse",&sol_a_sig_stop,&sol_a_sig_stop_thumb},
{"sig_shield","pulse",&sol_a_sig_shield,&sol_a_sig_shield_thumb},
{"sig_alert","pulse",&sol_a_sig_alert,&sol_a_sig_alert_thumb},
{"sig_input","pulse",&sol_a_sig_input,&sol_a_sig_input_thumb},
{"sig_search","scan",&sol_a_sig_search,&sol_a_sig_search_thumb},
{"sig_power","charge",&sol_a_sig_power,&sol_a_sig_power_thumb},
{"sig_heart","pulse",&sol_a_sig_heart,&sol_a_sig_heart_thumb}
};
const sol_art_entry *sol_art_find(const char *id){for(unsigned i=0;i<sizeof(entries)/sizeof(entries[0]);i++){if(!strcmp(entries[i].id,id))return &entries[i];}return &entries[0];}
typedef struct {const char *name;const lv_image_dsc_t *image[3];} motion;
static const motion motions[]={
{"reel",{&sol_anim_reel_0,&sol_anim_reel_1,&sol_anim_reel_2}},
{"signal",{&sol_anim_signal_0,&sol_anim_signal_1,&sol_anim_signal_2}},
{"trace",{&sol_anim_trace_0,&sol_anim_trace_1,&sol_anim_trace_2}},
{"cursor",{&sol_anim_cursor_0,&sol_anim_cursor_1,&sol_anim_cursor_2}},
{"fan",{&sol_anim_fan_0,&sol_anim_fan_1,&sol_anim_fan_2}},
{"transfer",{&sol_anim_transfer_0,&sol_anim_transfer_1,&sol_anim_transfer_2}},
{"charge",{&sol_anim_charge_0,&sol_anim_charge_1,&sol_anim_charge_2}},
{"scan",{&sol_anim_scan_0,&sol_anim_scan_1,&sol_anim_scan_2}},
{"working",{&sol_anim_working_0,&sol_anim_working_1,&sol_anim_working_2}},
{"success",{&sol_anim_success_0,&sol_anim_success_1,&sol_anim_success_2}},
{"error",{&sol_anim_error_0,&sol_anim_error_1,&sol_anim_error_2}},
{"stop",{&sol_anim_stop_0,&sol_anim_stop_1,&sol_anim_stop_2}},
{"print",{&sol_anim_print_0,&sol_anim_print_1,&sol_anim_print_2}},
{"pulse",{&sol_anim_pulse_0,&sol_anim_pulse_1,&sol_anim_pulse_2}}
};
const lv_image_dsc_t *sol_motion_frame(const char *name,unsigned frame){for(unsigned i=0;i<sizeof(motions)/sizeof(motions[0]);i++){if(!strcmp(motions[i].name,name))return motions[i].image[frame%3];}return motions[0].image[frame%3];}
const lv_image_dsc_t *sol_home_art(unsigned hour){return hour<5||hour>=20?&sol_home_night:hour<8?&sol_home_dawn:hour<17?&sol_home_day:&sol_home_dusk;}
