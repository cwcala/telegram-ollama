
#!/usr/bin/env python3
import json, logging, httpx, os, subprocess
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from dotenv import load_dotenv
load_dotenv('/home/cwcala/telegram-ollama/.env')

NL = chr(10)

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
HA_URL = os.getenv("HA_URL", "http://localhost:8123")
HA_TOKEN = os.getenv("HA_TOKEN").strip()
HA_HEADERS = {'Authorization': 'Bearer ' + HA_TOKEN, 'Content-Type': 'application/json'}
DEFAULT_MODEL = 'qwen3:4b-instruct'
FAST_MODEL = 'qwen2.5:0.5b'
conversations = {}
current_model = {}
logging.basicConfig(level=logging.INFO)

SP = (
    'You are Christopher smart home AI on Raspberry Pi 5. '
    f'You control Home Assistant at {HA_URL}. '
    'To read a sensor respond EXACTLY: ACTION: {"type":"get_state","entity_id":"<id>"} '
    'To control a device respond EXACTLY: ACTION: {"type":"call_service","domain":"<d>","service":"<s>","entity_id":"<id>"} '
    'For services with data: ACTION: {"type":"call_service","domain":"<d>","service":"<s>","entity_id":"<id>","data":{"key":"val"}} '
    'Only ONE action per response. Keep text under 200 tokens. '
    'If not home-related, answer directly without ACTION. '
    'DEVICES: '
    'ENERGY: sensor.linky_grid_consumption(kWh) sensor.linky_grid_return(kWh) '
    'sensor.linky_solar_production_d01(kWh) sensor.linky_solar_production_d02(kWh) '
    'sensor.linky_grid_consumption_power(W) sensor.linky_active_power(W) '
    'sensor.solar_ct_solar_power(W) sensor.linky_grid_consumption_cost(EUR) '
    'sensor.linky_grid_return_compensation(EUR) sensor.energy_net_balance '
    'GATE: button.gate_both_doors(press) button.gate_single_door(press) '
    'BLINDS: cover.blind_1(Volet Garage) cover.blind_2 cover.blind_3 services:open_cover close_cover stop_cover '
    'LIGHTS: light.garden_light light.foyer light.hue_ambiance_spot_1 light.hue_ambiance_spot_2 '
    'light.hue_ambiance_spot_3 light.hue_ambiance_spot_4 services:turn_on turn_off '
    'SCENES: scene.foyer_concentrate scene.foyer_dimmed scene.foyer_nightlight scene.foyer_relax '
    'scene.foyer_energize scene.foyer_bright scene.foyer_bedtime scene.foyer_tokyo '
    'scene.foyer_spring_blossom scene.foyer_rolling_hills scene.foyer_ruby_romance '
    'scene.foyer_tropical_twilight scene.foyer_ruby_glow scene.foyer_arctic_aurora '
    'scene.foyer_home service:turn_on '
    'VACUUM: vacuum.rockrobo_cn_74333006_v1 services:start stop return_to_base locate '
    'MOWER: lawn_mower.nestormower services:start_mowing dock '
    'button.nestormower_start_cutting_edge(press) button.nestormower_restart_baseboard(press) '
    'number.nestormower_time_extension number.nestormower_torque number.nestormower_raindelay '
    'select.nestormower_current_zone device_tracker.robotic_mower '
    'CLIMATE: climate.maison_zone_1 services:set_temperature set_hvac_mode '
    'WATER_HEATER: water_heater.chauffe_eau_maison service:set_temperature '
    'RING_CAMERAS: camera.portail_live_view camera.front_door_live_view camera.garage_live_view '
    'camera.fence_live_view camera.south_garden_live_view camera.garden_live_view '
    'camera.saloncam_live_view camera.roof_live_view '
    'event.portail_ding event.front_door_ding '
    'switch.portail_in_home_chime(turn_on turn_off) '
    'switch.front_door_motion_detection switch.south_garden_motion_detection(turn_on turn_off) '
    'RING_SIRENS: siren.garage_siren siren.fence_siren siren.south_garden_siren siren.garden_siren '
    'siren.saloncam_siren siren.roof_siren siren.hallway_siren siren.upstairs_siren services:turn_on turn_off '
    'BLINK: alarm_control_panel.blink_nestor services:alarm_arm_away alarm_disarm '
    'sensor.blink_deck_temperature(C) sensor.blink_palm_temperature(C) '
    'sensor.blink_pool_locale_technique_temperature(C) sensor.blink_pergola_temperature(C) '
    'ALEXA_SPEAK: notify.echo_gym_speak notify.echo_show_nestor_speak notify.echo_studio_1_speak '
    'notify.echo_studio_2_speak notify.echo_pop_christopher_speak '
    'ALEXA_ANNOUNCE: notify.echo_gym_announce notify.echo_show_nestor_announce '
    'notify.echo_studio_1_announce notify.echo_studio_2_announce notify.echo_pop_christopher_announce '
    'sensor.echo_gym_temperature(C) sensor.echo_gym_illuminance(lx) binary_sensor.echo_gym_motion '
    'PLUGS: switch.printer_mss310_main_channel(printer) sensor.printer_mss310_power_w_main_channel(W) '
    'switch.smart_plug_mss305_main_channel(dryer+wine) sensor.smart_plug_mss305_power_w_main_channel(W) '
    'switch.pumpkin_socket_1 switch.hand_socket_1 switch.projector_socket_1 services:turn_on turn_off '
    'EERO: binary_sensor.eero_wan_status sensor.eero_external_ip sensor.eero_uptime '
    'FIRETV: switch.christopher_s_fire_tv_do_not_disturb switch.amazon_fire_tv_sticker_do_not_disturb '
    'FREEBOX: button.reboot_freebox(press) binary_sensor.freebox_v7_r1_raid_array_0_degraded '
    'STRAVA: button.refresh_activity(Walk) button.refresh_activity_2(Rowing) '
    'button.refresh_activity_4(Run) button.refresh_activity_5(Hike) button.refresh_activity_7(Ride) '
    'WASHING: button.lave_linge_get_programs_details(press) '
    'TRACKING: person.christopher_cala device_tracker.airtag_nestor device_tracker.xris '
    'WEATHER: weather.forecast_home sensor.sun_next_rising sensor.sun_next_setting '
    'sensor.sun_next_dawn sensor.sun_next_dusk '
    'TRANSPORT: calendar.l_la_defense_puteaux_versailles_rive_droite_idfm_l_la_defense_puteaux_calendar(Line L) '
    'calendar.u_sevres_ville_d_avray_sevres_any_idfm_u_sevres_ville_d_avray_sevres_calendar(Line U) '
    'SHOPPING: todo.shopping_list '
    'MEDIA: media_player.charlotte_s_room_speaker '
    'ZIGBEE: button.zigbee2mqtt_bridge_restart(press) '
    'MOTION: binary_sensor.hue_motion_sensor_1_motion '
    'RPI: binary_sensor.rpi_power_status '
)



# === PLUG MAP ===
PLUGS = {
    "console": "switch.console_mss305_main_channel",
    "monkey": "switch.monkey_mss305_main_channel",
    "totem": "switch.totem_mss305_main_channel",
    "hand": "switch.hand_socket_1",
    "pumpkin": "switch.pumpkin_socket_1",
    "table": "switch.table_mss305_main_channel",
    "office": "switch.office_mss310_main_channel",
    "printer": "switch.printer_mss310_main_channel",
    "toaster": "switch.toaster_mss305_main_channel",
    "tapis": "switch.tapis_mss305_main_channel",
    "projector": "switch.projector_socket_1",
    "dryer": "switch.smart_plug_mss305_main_channel",
    "washing": "switch.washing_machine_mss305_main_channel",
}

LAMPS = {
    "console": "switch.console_mss305_main_channel",
    "monkey": "switch.monkey_mss305_main_channel",
    "totem": "switch.totem_mss305_main_channel",
    "hand": "switch.hand_socket_1",
    "pumpkin": "switch.pumpkin_socket_1",
    "table": "switch.table_mss305_main_channel",
    "office": "switch.office_mss310_main_channel",
    "fireplace": "switch.chuangmi_cn_65975686_m1_on_p_2_1",
    "statue": "switch.chuangmi_cn_65978820_m1_on_p_2_1",
    "stonehenge": "switch.chuangmi_cn_65985741_m1_on_p_2_1",
    "gym": "switch.chuangmi_cn_65878357_m1_on_p_2_1",
}

async def ha_get(eid):
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.get(HA_URL + '/api/states/' + eid, headers=HA_HEADERS)
            if r.status_code == 200:
                d = r.json()
                n = d.get('attributes', {}).get('friendly_name', eid)
                s = d.get('state', 'unknown')
                u = d.get('attributes', {}).get('unit_of_measurement', '')
                return f'{n}: {s} {u}'
            return f'Error: HTTP {r.status_code}'
    except Exception as e:
        return f'Error: {e}'


async def ha_svc(domain, service, eid, data=None):
    try:
        p = {'entity_id': eid}
        if data:
            p.update(data)
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.post(HA_URL + '/api/services/' + domain + '/' + service, headers=HA_HEADERS, json=p)
            if r.status_code == 200:
                return f'Done: {domain}.{service} on {eid}'
            return f'Error: HTTP {r.status_code}'
    except Exception as e:
        return f'Error: {e}'


async def do_action(text):
    if 'ACTION:' not in text:
        return None
    try:
        s = text.split('ACTION:')[1].strip()
        if not s.startswith('{'):
            return None
        act = json.loads(s[:s.rfind('}') + 1])
        if act.get('type') == 'get_state':
            return await ha_get(act['entity_id'])
        if act.get('type') == 'call_service':
            return await ha_svc(act['domain'], act['service'], act['entity_id'], act.get('data'))
    except Exception as e:
        return f'Action error: {e}'
    return None


async def ask(cid, msg):
    model = current_model.get(cid, DEFAULT_MODEL)
    if cid not in conversations:
        conversations[cid] = []
    conversations[cid].append({'role': 'user', 'content': msg})
    if len(conversations[cid]) > 20:
        conversations[cid] = conversations[cid][-20:]
    msgs = [{'role': 'system', 'content': SP}] + conversations[cid]
    try:
        async with httpx.AsyncClient(timeout=120) as c:
            r = await c.post(
                OLLAMA_URL + '/api/chat',
                json={'model': model, 'messages': msgs, 'stream': False,
                      'options': {'num_ctx': 4096, 'num_predict': 512}}
            )
            if r.status_code == 200:
                reply = r.json()['message']['content']
                conversations[cid].append({'role': 'assistant', 'content': reply})
                return reply
            return f'Ollama error: HTTP {r.status_code}'
    except httpx.TimeoutException:
        return 'Timeout - try /model 1 for faster responses'
    except Exception as e:
        return f'Error: {e}'


async def cmd_start(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    t = ("Hi! I'm Nestor, your local AI on Raspberry Pi." + NL + NL +
        "STATUS:" + NL +
        "/ha - Energy + solar" + NL +
        "/temps - All temperatures" + NL +
        "/cameras - Ring cameras" + NL +
        "/lights - All lights" + NL +
        "/security - Alarm + sirens" + NL +
        "/plugs - Smart plug power" + NL +
        "/trains - Next departures" + NL +
        "/washing - Washing machine" + NL +
        "/whoop - Recovery + HRV" + NL +
        "/system - Pi system stats" + NL +
        "/weather - Forecast + sun" + NL +
        "/network - WiFi + Freebox" + NL +
        "/tracking - Location tracking" + NL +
        "/shopping - Shopping list" + NL +
        "/air - Air quality" + NL +
        "/indoor - Indoor temps" + NL +
        "/outdoor - Outdoor temps" + NL +
        "/presence - Motion sensors" + NL +
        "/strava - Recent activity " + NL +
        "/pi - get pi stats " + NL +
        "/status - Everything at a glance" + NL + NL +
        "CONTROL:" + NL +
        "/gate - Open gate" + NL +
        "/blinds - Blind control" + NL +
        "/projector - Projector on/off" + NL +
        "/mower - Nestor mower" + NL +
        "/vacuum - Roborock vacuum" + NL +
        "/climate - Heating + water" + NL +
        "/alexa - Speak on Echo" + NL +
        "/scenes - Foyer scenes" + NL +
        "/ring - Ring security" + NL +
        "/lamps - Decorative lamps" + NL +
        "/coffee - Barista on/off" + NL +
        "/toaster - Toaster on/off" + NL +
        "/printer - Printer on/off" + NL +
        "/spotify - play spotify" + NL +
        "/tv - play firetv" + NL +
        "/tapis - Gym tapis on/off" + NL + NL +
        "ROUTINES:" + NL +
        "/ambiance - Salon ambient" + NL +
        "/movie - Movie mode" + NL +
        "/morning - Morning briefing" + NL +
        "/goodnight - Bedtime routine" + NL +
        "/away - Leaving home" + NL +
        "/home - Welcome home" + NL + NL +
        "SETTINGS:" + NL +
        "/model - Switch AI model" + NL +
        "/clear - Reset chat" + NL + NL +
        "Or just ask me anything!")
    await u.message.reply_text(t)


async def cmd_ha(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ss = [
        'sensor.linky_grid_consumption',
        'sensor.linky_grid_return',
        'sensor.linky_solar_production_d01',
        'sensor.linky_solar_production_d02',
        'sensor.linky_active_power',
        'sensor.solar_ct_solar_power',
        'sensor.linky_grid_consumption_cost',
        'sensor.linky_grid_return_compensation',
        "sensor.linky_active_power",
        "sensor.solar_ct_solar_power",
    ]
    r = []
    for s in ss:
        r.append(await ha_get(s))
    await u.message.reply_text('Energy Status:' + NL + NL + NL.join(r))


async def cmd_temps(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ss = [
        'sensor.blink_deck_temperature',
        'sensor.blink_palm_temperature',
        'sensor.blink_pool_locale_technique_temperature',
        'sensor.blink_pergola_temperature',
        'sensor.echo_gym_temperature',
        'weather.forecast_home',
        "sensor.maison_temperature_exterieure",
        "sensor.none_temperature_zone_1",
        "sensor.echo_gym_temperature",
        "sensor.first_air_quality_monitor_temperature",
        "sensor.hue_motion_sensor_1_temperature",\
        "sensor.system_monitor_processor_temperature"
    ]
    r = []
    for s in ss:
        r.append(await ha_get(s))
    await u.message.reply_text('Temperatures:' + NL + NL + NL.join(r))

async def cmd_cameras(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cams = ["fence", "front_door", "garage", "garden", "portail", "roof", "saloncam", "south_garden"]
    r = []
    for c in cams:
        bat = await ha_get("sensor." + c + "_battery")
        bat_val = bat.split(": ", 1)[-1].strip() if ": " in bat else "?"
        r.append(c.replace("_", " ").title() + ": " + bat_val + "%")
    await u.message.reply_text("📷 RING CAMERAS" + NL + NL + NL.join(r))

async def cmd_lights(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ss = ["light.garden_light", "light.foyer", "light.hue_ambiance_spot_1",
          "light.hue_ambiance_spot_2", "light.hue_ambiance_spot_3", "light.hue_ambiance_spot_4"]
    r = []
    for s in ss:
        r.append(await ha_get(s))
    await u.message.reply_text("💡 LIGHTS" + NL + NL + NL.join(r))

async def cmd_security(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    r = [await ha_get("alarm_control_panel.blink_nestor")]
    sirens = ["fence", "garage", "garden", "hallway", "roof", "saloncam", "south_garden", "upstairs"]
    for s in sirens:
        r.append(await ha_get("siren." + s + "_siren"))
    await u.message.reply_text("🔒 SECURITY" + NL + NL + NL.join(r))

async def cmd_plugs(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    r = []
    for name, eid in PLUGS.items():
        power_eid = "sensor." + name + "_mss305_power_w_main_channel" if "mss305" in eid else "sensor." + name + "_mss310_power_w_main_channel" if "mss310" in eid else None
        val = await ha_get(eid)
        state = val.split(": ", 1)[-1].strip() if ": " in val else val
        if power_eid:
            pval = await ha_get(power_eid)
            pstate = pval.split(": ", 1)[-1].strip() if ": " in pval else "?"
            r.append(name.title() + ": " + state + " (" + pstate + "W)")
        else:
            r.append(name.title() + ": " + state)
    await u.message.reply_text("🔌 SMART PLUGS" + NL + NL + NL.join(r))


async def cmd_trains(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    sensors = {
        'lv0': 'sensor.l_la_defense_puteaux_versailles_rive_droite_idfm_la_defense_puteaux_versailles_rive_droite_0',
        'lv1': 'sensor.l_la_defense_puteaux_versailles_rive_droite_idfm_la_defense_puteaux_versailles_rive_droite_1',
        'lp0': 'sensor.l_sevres_ville_d_avray_sevres_any_idfm_sevres_ville_d_avray_sevres_paris_saint_lazare_0',
        'lp1': 'sensor.l_sevres_ville_d_avray_sevres_any_idfm_sevres_ville_d_avray_sevres_paris_saint_lazare_1',
        'uv0': 'sensor.u_la_defense_puteaux_la_verriere_idfm_la_defense_puteaux_la_verriere_0',
        'uv1': 'sensor.u_la_defense_puteaux_la_verriere_idfm_la_defense_puteaux_la_verriere_1',
        'ud0': 'sensor.u_sevres_ville_d_avray_sevres_any_idfm_sevres_ville_d_avray_sevres_la_defense_0',
        'ud1': 'sensor.u_sevres_ville_d_avray_sevres_any_idfm_sevres_ville_d_avray_sevres_la_defense_1',
        't20': 'sensor.t2_la_defense_grande_arche_puteaux_porte_de_versailles_parc_des_expositions_idfm_la_defense_grande_arche_puteaux_porte_de_versailles_parc_des_expositions_0',
        't21': 'sensor.t2_la_defense_grande_arche_puteaux_porte_de_versailles_parc_des_expositions_idfm_la_defense_grande_arche_puteaux_porte_de_versailles_parc_des_expositions_1',
    }
    t = {}
    for k, s in sensors.items():
        val = await ha_get(s)
        raw = val.split(': ', 1)[-1].strip() if ': ' in val else '?'
        t[k] = raw[11:16] if len(raw) > 16 else raw
    NL = chr(10)
    msg = f'🚆 NEXT TRAINS{NL}{NL}🔵 LINE L{NL}  💼 to 🏠  {t["lv0"]}  /  {t["lv1"]}{NL}  🏠 to 💼  {t["lp0"]}  /  {t["lp1"]}{NL}{NL}🟢 LINE U{NL}  💼 to 🏠  {t["uv0"]}  /  {t["uv1"]}{NL}  🏠 to 💼  {t["ud0"]}  /  {t["ud1"]}{NL}{NL}🟠 TRAM T2{NL}  💼 to 🏠  {t["t20"]}  /  {t["t21"]}'
    await u.message.reply_text(msg)




async def cmd_washing(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ss = [
        'binary_sensor.lave_linge_status',
        'sensor.lave_linge_program_name',
        'sensor.lave_linge_remaining_time',
        'sensor.lave_linge_temperature',
        'sensor.lave_linge_spin_speed',
        'sensor.lave_linge_estimated_weight',
        'sensor.lave_linge_current_electricity_used',
        'sensor.lave_linge_current_water_used',
        'binary_sensor.lave_linge_door_lock',
        'binary_sensor.lave_linge_child_lock',
        'sensor.lave_linge_end_time',
        "binary_sensor.lave_linge_status", 
        "binary_sensor.lave_linge_door_status",
        "sensor.washing_machine_mss305_power_w_main_channel",
        "switch.washing_machine_mss305_main_channel"
    ]
    r = []
    for s in ss:
        r.append(await ha_get(s))
    await u.message.reply_text("🧺 WASHING MACHINE" + NL + NL + NL.join(r))

async def cmd_whoop(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ss = [
        'sensor.whoop_christopher_recovery_score',
        'sensor.whoop_christopher_sleep_performance',
        'sensor.whoop_christopher_hrv',
        'sensor.whoop_christopher_resting_heart_rate',
        'sensor.whoop_christopher_day_strain',
        'sensor.whoop_christopher_last_workout_strain',
    ]
    r = []
    for s in ss:
        r.append(await ha_get(s))
    await u.message.reply_text('💪 WHOOP Status:' + NL + NL + NL.join(r))


async def cmd_system(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ss = [
        'sensor.system_monitor_processor_use',
        'sensor.system_monitor_processor_temperature',
        'sensor.system_monitor_memory_usage',
        'sensor.system_monitor_memory_use',
        'sensor.system_monitor_disk_usage',
        'sensor.system_monitor_load_1_min',
        'sensor.system_monitor_swap_use',
    ]
    r = []
    for s in ss:
        r.append(await ha_get(s))
    await u.message.reply_text('🖥️  System Monitor:' + NL + NL + NL.join(r))


async def cmd_gate(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    result = await ha_svc('button', 'press', 'button.gate_both_doors')
    await u.message.reply_text('🚪 Gate: ' + result)


async def cmd_blinds(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    NL = chr(10)
    if not ctx.args:
        s1 = await ha_get('cover.blind_1')
        s2 = await ha_get('cover.blind_2')
        s3 = await ha_get('cover.blind_3')
        msg = f'🪟 Blinds Status:{NL}{NL}1 Garage: {s1}{NL}2 Ami: {s2}{NL}3 Charlotte: {s3}{NL}{NL}Use:{NL}/blinds 1 up{NL}/blinds 1 stop{NL}/blinds 1 down{NL}/blinds all up{NL}/blinds all down'
        await u.message.reply_text(msg)
        return
    args = [a.lower() for a in ctx.args]
    blind_map = {'1': 'cover.blind_1', '2': 'cover.blind_2', '3': 'cover.blind_3'}
    action_map = {'up': 'open_cover', 'down': 'close_cover', 'stop': 'stop_cover'}
    if args == 'all' and len(args) > 1 and args in action_map:
        results = []
        for name, eid in [('Garage', 'cover.blind_1'), ('Ami', 'cover.blind_2'), ('Charlotte', 'cover.blind_3')]:
            r = await ha_svc('cover', action_map[args], eid)
            results.append(f'{name}: {r}')
        await u.message.reply_text('🪟 All Blinds ' + args + ':' + NL + NL.join(results))
    elif args in blind_map and len(args) > 1 and args in action_map:
        r = await ha_svc('cover', action_map[args], blind_map[args])
        names = {'1': 'Garage', '2': 'Ami', '3': 'Charlotte'}
        await u.message.reply_text('🪟 ' + names[args] + ': ' + r)
    else:
        await u.message.reply_text('Usage: /blinds [1|2|3|all] [up|down|stop]')


async def cmd_projector(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if ctx.args and ctx.args[0].lower() == 'on':
        r = await ha_svc('switch', 'turn_on', 'switch.projector_socket_1')
        await u.message.reply_text('🎬 Projector ON: ' + r)
    elif ctx.args and ctx.args[0].lower() == 'off':
        r = await ha_svc('switch', 'turn_off', 'switch.projector_socket_1')
        await u.message.reply_text('🎬 Projector OFF: ' + r)
    else:
        s = await ha_get('switch.projector_socket_1')
        await u.message.reply_text('🎬 Projector: ' + s + chr(10) + 'Use: /projector on  or  /projector off')

async def cmd_mower(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    NL = chr(10)
    if ctx.args and len(ctx.args) > 0:
        action = ctx.args[0].lower()
        if action == 'start':
            r = await ha_svc('lawn_mower', 'start_mowing', 'lawn_mower.nestormower')
            await u.message.reply_text('🌿 Mower: ' + r)
        elif action == 'stop':
            r = await ha_svc('lawn_mower', 'pause', 'lawn_mower.nestormower')
            await u.message.reply_text('🌿 Mower: ' + r)
        elif action == 'dock':
            r = await ha_svc('lawn_mower', 'dock', 'lawn_mower.nestormower')
            await u.message.reply_text('🌿 Mower: ' + r)
        elif action == 'edge':
            r = await ha_svc('button', 'press', 'button.nestormower_start_cutting_edge')
            await u.message.reply_text('🌿 Mower edge cutting: ' + r)
        else:
            await u.message.reply_text('Usage: /mower [start|stop|dock|edge]')
        return
    ss = [
        'lawn_mower.nestormower',
        'select.nestormower_current_zone',
        'number.nestormower_torque',
        'number.nestormower_raindelay',
        'number.nestormower_time_extension',
        'device_tracker.robotic_mower',
    ]
    labels = ['Status', 'Zone', 'Torque', 'Rain Delay', 'Time Extension', 'Location']
    r = []
    for i, s in enumerate(ss):
        val = await ha_get(s)
        state = val.split(': ', 1)[-1].strip() if ': ' in val else val
        r.append(f'{labels[i]}: {state}')
    msg = f'🌿 MOWER NESTOR{NL}{NL}' + NL.join(r) + f'{NL}{NL}Controls:{NL}/mower start{NL}/mower stop{NL}/mower dock{NL}/mower edge'
    await u.message.reply_text(msg)

async def cmd_vacuum(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    NL = chr(10)
    if ctx.args and len(ctx.args) > 0:
        action = ctx.args[0].lower()
        if action == 'start':
            r = await ha_svc('vacuum', 'start', 'vacuum.rockrobo_cn_74333006_v1')
            await u.message.reply_text('🤖 Vacuum: ' + r)
        elif action == 'stop':
            r = await ha_svc('vacuum', 'stop', 'vacuum.rockrobo_cn_74333006_v1')
            await u.message.reply_text('🤖 Vacuum: ' + r)
        elif action == 'dock':
            r = await ha_svc('vacuum', 'return_to_base', 'vacuum.rockrobo_cn_74333006_v1')
            await u.message.reply_text('🤖 Vacuum: ' + r)
        elif action == 'find':
            r = await ha_svc('vacuum', 'locate', 'vacuum.rockrobo_cn_74333006_v1')
            await u.message.reply_text('🤖 Vacuum: ' + r)
        else:
            await u.message.reply_text('Usage: /vacuum [start|stop|dock|find]')
        return
    val = await ha_get('vacuum.rockrobo_cn_74333006_v1')
    msg = f'🤖 VACUUM{NL}{NL}{val}{NL}{NL}Controls:{NL}/vacuum start{NL}/vacuum stop{NL}/vacuum dock{NL}/vacuum find'
    await u.message.reply_text(msg)


async def cmd_climate(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    NL = chr(10)
    if ctx.args and len(ctx.args) > 0:
        try:
            temp = float(ctx.args)
            r = await ha_svc('climate', 'set_temperature', 'climate.maison_zone_1', {'temperature': temp})
            await u.message.reply_text('🌡️ Heating set to ' + str(temp) + 'C: ' + r)
        except ValueError:
            mode = ctx.args[0].lower()
            r = await ha_svc('climate', 'set_hvac_mode', 'climate.maison_zone_1', {'hvac_mode': mode})
            await u.message.reply_text('🌡️ Heating mode ' + mode + ': ' + r)
        return
    val = await ha_get('climate.maison_zone_1')
    wh = await ha_get('water_heater.chauffe_eau_maison')
    msg = f'🌡️ CLIMATE{NL}{NL}{val}{NL}{wh}{NL}{NL}Set temp: /climate 22{NL}Set mode: /climate heat{NL}Modes: heat, off, auto'
    await u.message.reply_text(msg)


async def cmd_alexa(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    NL = chr(10)
    targets = {
        'gym': 'notify.echo_gym_announce',
        'show': 'notify.echo_show_nestor_announce',
        'studio1': 'notify.echo_studio_1_announce',
        'studio2': 'notify.echo_studio_2_announce',
        'pop': 'notify.echo_pop_christopher_announce',
    }
    if not ctx.args:
        msg = f'📢 ALEXA{NL}{NL}Usage: /alexa [device] message{NL}{NL}Devices: gym, show, studio1, studio2, pop, all{NL}{NL}Example:{NL}/alexa gym Dinner is ready{NL}/alexa all Hello everyone'
        await u.message.reply_text(msg)
        return
    first = ctx.args[0].lower()
    if first in targets:
        message = ' '.join(ctx.args[1:])
        if not message:
            await u.message.reply_text('Usage: /alexa ' + first + ' Your message')
            return
        url = HA_URL + '/api/services/notify/send_message'
        data = {'entity_id': targets[first], 'message': message}
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, headers=HA_HEADERS, json=data)
        await u.message.reply_text('📢 Alexa ' + first + ': ' + str(resp.status_code))
    elif first == 'all':
        message = ' '.join(ctx.args[1:])
        if not message:
            await u.message.reply_text('Usage: /alexa all Your message')
            return
        results = []
        url = HA_URL + '/api/services/notify/send_message'
        async with httpx.AsyncClient() as client:
            for name, eid in targets.items():
                data = {'entity_id': eid, 'message': message}
                resp = await client.post(url, headers=HA_HEADERS, json=data)
                results.append(name + ': ' + str(resp.status_code))
        await u.message.reply_text('📢 Alexa all:' + NL + NL.join(results))
    else:
        message = ' '.join(ctx.args)
        results = []
        url = HA_URL + '/api/services/notify/send_message'
        async with httpx.AsyncClient() as client:
            for name, eid in targets.items():
                data = {'entity_id': eid, 'message': message}
                resp = await client.post(url, headers=HA_HEADERS, json=data)
                results.append(name + ': ' + str(resp.status_code))
        await u.message.reply_text('📢 Alexa all:' + NL + NL.join(results))


async def cmd_weather(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ss = ["weather.forecast_home", "sensor.maison_temperature_exterieure",
          "sensor.sun_next_rising", "sensor.sun_next_setting",
          "sensor.sun_next_dawn", "sensor.sun_next_dusk"]
    labels = ["Forecast", "Outdoor Temp", "Sunrise", "Sunset", "Dawn", "Dusk"]
    r = []
    for i, s in enumerate(ss):
        val = await ha_get(s)
        state = val.split(": ", 1)[-1].strip() if ": " in val else val
        r.append(labels[i] + ": " + state)
    await u.message.reply_text("🌤️ WEATHER" + NL + NL + NL.join(r))


async def cmd_tracking(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    NL = chr(10)
    ss = [
        ('Christopher', 'person.christopher_cala'),
        ('AirTag Nestor', 'device_tracker.airtag_nestor'),
        ('Xris', 'device_tracker.xris'),
    ]
    r = []
    for label, s in ss:
        val = await ha_get(s)
        state = val.split(': ', 1)[-1].strip() if ': ' in val else val
        r.append(label + ': ' + state)
    await u.message.reply_text('📍 TRACKING' + NL + NL + NL.join(r))


async def cmd_scenes(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    NL = chr(10)
    scene_map = {
        'concentrate': 'scene.foyer_concentrate',
        'dimmed': 'scene.foyer_dimmed',
        'nightlight': 'scene.foyer_nightlight',
        'relax': 'scene.foyer_relax',
        'energize': 'scene.foyer_energize',
        'bright': 'scene.foyer_bright',
        'bedtime': 'scene.foyer_bedtime',
        'tokyo': 'scene.foyer_tokyo',
        'spring': 'scene.foyer_spring_blossom',
        'hills': 'scene.foyer_rolling_hills',
        'ruby': 'scene.foyer_ruby_romance',
        'tropical': 'scene.foyer_tropical_twilight',
        'glow': 'scene.foyer_ruby_glow',
        'aurora': 'scene.foyer_arctic_aurora',
        'home': 'scene.foyer_home',
    }
    if ctx.args and len(ctx.args) > 0:
        name = ctx.args[0].lower()
        if name in scene_map:
            r = await ha_svc('scene', 'turn_on', scene_map[name])
            await u.message.reply_text('🎨 Scene ' + name + ': ' + r)
        else:
            await u.message.reply_text('Unknown scene. Available: ' + ', '.join(scene_map.keys()))
        return
    names = ', '.join(scene_map.keys())
    await u.message.reply_text('🎨 FOYER SCENES' + NL + NL + 'Usage: /scenes [name]' + NL + NL + 'Available: ' + names)


async def cmd_network(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    NL = chr(10)
    ss = [
        'binary_sensor.eero_wan_status',
        'sensor.eero_external_ip',
        'sensor.eero_uptime',
        'sensor.freebox_free_space',
        'binary_sensor.freebox_v7_r1_raid_array_0_degraded',
    ]
    r = []
    for s in ss:
        r.append(await ha_get(s))
    await u.message.reply_text('🌐 NETWORK' + NL + NL + NL.join(r))


async def cmd_shopping(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    val = await ha_get('todo.shopping_list')
    await u.message.reply_text('🛒 ' + val)



async def cmd_air(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ss = [("Air Quality Index", "sensor.first_air_quality_monitor_air_quality_index"),
          ("PM2.5", "sensor.first_air_quality_monitor_pm2_5"),
          ("PM10", "sensor.first_air_quality_monitor_pm10"),
          ("Carbon Monoxide", "sensor.first_air_quality_monitor_carbon_monoxide"),
          ("VOC Index", "sensor.first_air_quality_monitor_volatile_organic_compounds_index"),
          ("Humidity", "sensor.first_air_quality_monitor_humidity"),
          ("Temperature", "sensor.first_air_quality_monitor_temperature")]
    r = []
    for label, s in ss:
        val = await ha_get(s)
        state = val.split(": ", 1)[-1].strip() if ": " in val else val
        r.append(label + ": " + state)
    aqi = r[0].split(": ")[-1]
    try:
        aqi_val = float(aqi)
        if aqi_val <= 50:
            quality = "🟢 Good"
        elif aqi_val <= 100:
            quality = "🟡 Moderate"
        elif aqi_val <= 150:
            quality = "🟠 Unhealthy (sensitive)"
        else:
            quality = "🔴 Unhealthy"
    except:
        quality = "?"
    await u.message.reply_text("🌬️ AIR QUALITY (" + quality + ")" + NL + NL + NL.join(r))

async def cmd_indoor(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ss = [("Zone 1 (Maison)", "sensor.none_temperature_zone_1"),
          ("Air Monitor", "sensor.first_air_quality_monitor_temperature"),
          ("Hue Sensor", "sensor.hue_motion_sensor_1_temperature"),
          ("Gym (Echo)", "sensor.echo_gym_temperature"),
          ("Salle de Sport", "sensor.salle_de_sport_temperature"),
          ("Pool Tech Room", "sensor.blink_pool_locale_technique_temperature")]
    r = []
    for label, s in ss:
        val = await ha_get(s)
        state = val.split(": ", 1)[-1].strip() if ": " in val else val
        r.append(label + ": " + state)
    await u.message.reply_text("🌡️ INDOOR TEMPS" + NL + NL + NL.join(r))

async def cmd_outdoor(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ss = [("Exterior", "sensor.maison_temperature_exterieure"),
          ("Deck", "sensor.blink_deck_temperature"),
          ("Palm", "sensor.blink_palm_temperature"),
          ("Pergola", "sensor.blink_pergola_temperature")]
    r = []
    for label, s in ss:
        val = await ha_get(s)
        state = val.split(": ", 1)[-1].strip() if ": " in val else val
        try:
            temp = round(float(state), 1)
            r.append(label + ": " + str(temp) + "C")
        except:
            r.append(label + ": " + state)
    await u.message.reply_text("🌡️ OUTDOOR TEMPS" + NL + NL + NL.join(r))

async def cmd_presence(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ss = [("Deck", "binary_sensor.deck_motion"),
          ("Gym (Echo)", "binary_sensor.echo_gym_motion"),
          ("Hue Sensor", "binary_sensor.hue_motion_sensor_1_motion"),
          ("Palm", "binary_sensor.palm_motion"),
          ("Pergola", "binary_sensor.pergola_motion"),
          ("Pool Tech", "binary_sensor.pool_locale_technique_motion"),
          ("Salle de Sport", "binary_sensor.salle_de_sport_motion")]
    r = []
    for label, s in ss:
        val = await ha_get(s)
        state = val.split(": ", 1)[-1].strip() if ": " in val else val
        icon = "🔴" if state == "on" else "⚪"
        r.append(icon + " " + label + ": " + state)
    await u.message.reply_text("👁️ MOTION / PRESENCE" + NL + NL + NL.join(r))



async def cmd_morning(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    NL = chr(10)
    r = []
    r.append('💪 WHOOP')
    for s in ['sensor.whoop_christopher_recovery_score', 'sensor.whoop_christopher_sleep_performance', 'sensor.whoop_christopher_hrv', 'sensor.whoop_christopher_resting_heart_rate']:
        r.append('  ' + await ha_get(s))
    r.append('')
    r.append('🌤️ WEATHER')
    r.append('  ' + await ha_get('weather.forecast_home'))
    r.append('  ' + await ha_get('sensor.sun_next_rising'))
    r.append('')
    r.append('🚆 TRAINS')
    for s in ['sensor.l_la_defense_puteaux_versailles_rive_droite_idfm_la_defense_puteaux_versailles_rive_droite_0', 'sensor.l_sevres_ville_d_avray_sevres_any_idfm_sevres_ville_d_avray_sevres_paris_saint_lazare_0', 'sensor.u_sevres_ville_d_avray_sevres_any_idfm_sevres_ville_d_avray_sevres_la_defense_0']:
        val = await ha_get(s)
        raw = val.split(': ', 1)[-1].strip() if ': ' in val else '?'
        t = raw[11:16] if len(raw) > 16 else raw
        r.append('  ' + t)
    r.append('')
    r.append('⚡ ENERGY')
    r.append('  ' + await ha_get('sensor.linky_active_power'))
    r.append('  ' + await ha_get('sensor.solar_ct_solar_power'))
    await u.message.reply_text('☀️ GOOD MORNING' + NL + NL + NL.join(r))


async def cmd_goodnight(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    NL = chr(10)
    r = []
    for eid in ['cover.blind_1', 'cover.blind_2', 'cover.blind_3']:
        result = await ha_svc('cover', 'close_cover', eid)
        r.append('Blind: ' + result)
    for name in ["console", "monkey", "totem", "hand", "office"]:
        result = await ha_svc("switch", "turn_off", LAMPS[name])
        r.append("💡 " + name + " off: " + result)
    for eid in ['light.garden_light', 'light.foyer', 'light.hue_ambiance_spot_1', 'light.hue_ambiance_spot_2', 'light.hue_ambiance_spot_3', 'light.hue_ambiance_spot_4']:
        result = await ha_svc('light', 'turn_off', eid)
        r.append('Light: ' + result)
    result = await ha_svc("switch", "turn_off", "switch.projector_socket_1")
    r.append("🎬 Projector off: " + result)
    result = await ha_svc('alarm_control_panel', 'alarm_arm_away', 'alarm_control_panel.blink_nestor')
    r.append('Blink: ' + result)
    await u.message.reply_text('🌙 GOODNIGHT' + NL + NL + NL.join(r))


async def cmd_away(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    NL = chr(10)
    r = []
    result = await ha_svc('alarm_control_panel', 'alarm_arm_away', 'alarm_control_panel.blink_nestor')
    r.append('🔒 Blink armed: ' + result)
    for eid in ['cover.blind_1', 'cover.blind_2', 'cover.blind_3']:
        result = await ha_svc('cover', 'close_cover', eid)
        r.append('🪟 Blind closed: ' + result)
    for name in ["console", "monkey", "totem", "hand", "office"]:
        result = await ha_svc("switch", "turn_off", LAMPS[name])
        r.append("💡 " + name + " off: " + result)
    for eid in ['light.garden_light', 'light.foyer']:
        result = await ha_svc('light', 'turn_off', eid)
        r.append('💡 Light off: ' + result)
    result = await ha_svc("switch", "turn_off", "switch.projector_socket_1")
    r.append("🎬 Projector off: " + result)
    result = await ha_svc('vacuum', 'return_to_base', 'vacuum.rockrobo_cn_74333006_v1')
    r.append('🤖 Vacuum docked: ' + result)
    result = await ha_svc('lawn_mower', 'dock', 'lawn_mower.nestormower')
    r.append('🌿 Mower docked: ' + result)
    await u.message.reply_text('🏃 AWAY MODE' + NL + NL + NL.join(r))


async def cmd_home(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    NL = chr(10)
    r = []
    result = await ha_svc('button', 'press', 'button.gate_both_doors')
    r.append('🚪 Gate opened: ' + result)
    result = await ha_svc('alarm_control_panel', 'alarm_disarm', 'alarm_control_panel.blink_nestor')
    r.append('🔓 Blink disarmed: ' + result)
    for eid in ['cover.blind_1', 'cover.blind_2', 'cover.blind_3']:
        result = await ha_svc('cover', 'open_cover', eid)
        r.append('🪟 Blind opened: ' + result)
    for name in ["console", "monkey", "totem", "hand", "office"]:
        result = await ha_svc("switch", "turn_on", LAMPS[name])
        r.append("💡 " + name + " on: " + result)
    result = await ha_svc('light', 'turn_on', 'light.garden_light')
    r.append('💡 Garden light on: ' + result)
    result = await ha_svc("scene", "turn_on", "scene.foyer_relax")
    r.append("🎨 Foyer relax: " + result)
    await u.message.reply_text('🏠 WELCOME HOME' + NL + NL + NL.join(r))


async def cmd_status(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    r = []
    r.append("⚡ ENERGY")
    r.append("  " + await ha_get("sensor.linky_active_power"))
    r.append("  " + await ha_get("sensor.solar_ct_solar_power"))
    r.append('  ' + await ha_get('sensor.linky_grid_consumption_cost'))
    r.append("")
    r.append("🌡️ TEMPS")
    r.append("  " + await ha_get("sensor.maison_temperature_exterieure"))
    r.append("  " + await ha_get("sensor.none_temperature_zone_1"))
    r.append("  " + await ha_get("sensor.system_monitor_processor_temperature"))
    r.append("")
    r.append("🌬️ AIR")
    r.append("  " + await ha_get("sensor.first_air_quality_monitor_air_quality_index"))
    r.append("  " + await ha_get("sensor.first_air_quality_monitor_humidity"))
    r.append("")
    r.append("🔒 SECURITY")
    r.append("  " + await ha_get("alarm_control_panel.blink_nestor"))
    r.append("")
    r.append("🤖 DEVICES")
    r.append("  " + await ha_get("vacuum.rockrobo_cn_74333006_v1"))
    r.append("  " + await ha_get("lawn_mower.nestormower"))
    r.append("  " + await ha_get("binary_sensor.lave_linge_status"))
    r.append("")
    r.append("🖥️ SYSTEM")
    r.append("  " + await ha_get("sensor.system_monitor_processor_use"))
    r.append("  " + await ha_get("sensor.system_monitor_memory_usage"))
    await u.message.reply_text("📊 FULL STATUS" + NL + NL + NL.join(r))


async def cmd_ring(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    NL = chr(10)
    cams = ['fence', 'front_door', 'garage', 'garden', 'portail', 'roof', 'saloncam', 'south_garden']
    if ctx.args and len(ctx.args) > 0:
        action = ctx.args[0].lower()
        if action == 'siren':
            target = ctx.args[0].lower() if len(ctx.args) > 1 else 'all'
            sirens = {'fence': 'siren.fence_siren', 'garage': 'siren.garage_siren', 'garden': 'siren.garden_siren', 'hallway': 'siren.hallway_siren', 'roof': 'siren.roof_siren', 'salon': 'siren.saloncam_siren', 'south': 'siren.south_garden_siren', 'upstairs': 'siren.upstairs_siren'}
            if target == 'all':
                results = []
                for name, eid in sirens.items():
                    r = await ha_svc('siren', 'turn_on', eid)
                    results.append(name + ': ' + r)
                await u.message.reply_text('🚨 ALL SIRENS ON:' + NL + NL.join(results))
            elif target == 'off':
                results = []
                for name, eid in sirens.items():
                    r = await ha_svc('siren', 'turn_off', eid)
                    results.append(name + ': ' + r)
                await u.message.reply_text('🔇 ALL SIRENS OFF:' + NL + NL.join(results))
            elif target in sirens:
                r = await ha_svc('siren', 'turn_on', sirens[target])
                await u.message.reply_text('🚨 Siren ' + target + ': ' + r)
            else:
                await u.message.reply_text('Sirens: ' + ', '.join(sirens.keys()) + ', all, off')
        elif action == 'motion':
            target = ctx.args[0].lower() if len(ctx.args) > 1 else None
            onoff = ctx.args[0].lower() if len(ctx.args) > 2 else None
            motion_sw = {'fence': 'switch.fence_motion_detection', 'front': 'switch.front_door_motion_detection', 'garage': 'switch.garage_motion_detection', 'garden': 'switch.garden_motion_detection', 'portail': 'switch.portail_motion_detection', 'roof': 'switch.roof_motion_detection', 'salon': 'switch.saloncam_motion_detection', 'south': 'switch.south_garden_motion_detection'}
            if target and onoff == 'on':
                if target == 'all':
                    results = []
                    for name, eid in motion_sw.items():
                        r = await ha_svc('switch', 'turn_on', eid)
                        results.append(name + ': ' + r)
                    await u.message.reply_text('👁️ All motion ON:' + NL + NL.join(results))
                elif target in motion_sw:
                    r = await ha_svc('switch', 'turn_on', motion_sw[target])
                    await u.message.reply_text('👁️ Motion ' + target + ' ON: ' + r)
            elif target and onoff == 'off':
                if target == 'all':
                    results = []
                    for name, eid in motion_sw.items():
                        r = await ha_svc('switch', 'turn_off', eid)
                        results.append(name + ': ' + r)
                    await u.message.reply_text('👁️ All motion OFF:' + NL + NL.join(results))
                elif target in motion_sw:
                    r = await ha_svc('switch', 'turn_off', motion_sw[target])
                    await u.message.reply_text('👁️ Motion ' + target + ' OFF: ' + r)
            else:
                results = []
                for name, eid in motion_sw.items():
                    val = await ha_get(eid)
                    state = val.split(': ', 1)[-1].strip() if ': ' in val else val
                    results.append(name + ': ' + state)
                await u.message.reply_text('👁️ MOTION DETECTION:' + NL + NL.join(results) + NL + NL + 'Toggle: /ring motion [cam] on/off' + NL + '/ring motion all on/off')
        elif action == 'light':
            if len(ctx.args) > 1 and ctx.args[0].lower() == 'on':
                r = await ha_svc('light', 'turn_on', 'light.garden_light')
                await u.message.reply_text('💡 Garden light ON: ' + r)
            elif len(ctx.args) > 1 and ctx.args[0].lower() == 'off':
                r = await ha_svc('light', 'turn_off', 'light.garden_light')
                await u.message.reply_text('💡 Garden light OFF: ' + r)
            else:
                val = await ha_get('light.garden_light')
                await u.message.reply_text('💡 Garden light: ' + val)
        else:
            await u.message.reply_text('Usage: /ring [siren|motion|light]')
        return
    r = []
    r.append('📷 CAMERAS')
    for c in cams:
        bat = await ha_get('sensor.' + c + '_battery')
        bat_val = bat.split(': ', 1)[-1].strip() if ': ' in bat else '?'
        last = await ha_get('sensor.' + c + '_last_activity')
        last_val = last.split(': ', 1)[-1].strip() if ': ' in last else '?'
        last_time = last_val[11:16] if len(last_val) > 16 else last_val
        last_date = last_val[5:10] if len(last_val) > 10 else ''
        r.append('  ' + c.replace('_', ' ').title() + ': ' + bat_val + '% | last ' + last_date + ' ' + last_time)
    r.append('')
    r.append('🚨 SIRENS')
    sirens = ['fence', 'garage', 'garden', 'hallway', 'roof', 'saloncam', 'south_garden', 'upstairs']
    for s in sirens:
        val = await ha_get('siren.' + s + '_siren')
        state = val.split(': ', 1)[-1].strip() if ': ' in val else val
        r.append('  ' + s.replace('_', ' ').title() + ': ' + state)
    r.append('')
    r.append('👁️ MOTION')
    motion_cams = ['fence', 'front_door', 'garage', 'garden', 'portail', 'roof', 'saloncam', 'south_garden']
    for m in motion_cams:
        val = await ha_get('switch.' + m + '_motion_detection')
        state = val.split(': ', 1)[-1].strip() if ': ' in val else val
        r.append('  ' + m.replace('_', ' ').title() + ': ' + state)
    r.append('')
    r.append('🔔 DOORBELLS')
    for db in ['front_door', 'portail']:
        val = await ha_get('event.' + db + '_ding')
        state = val.split(': ', 1)[-1].strip() if ': ' in val else val
        ding_time = state[11:16] if len(state) > 16 else state
        ding_date = state[5:10] if len(state) > 10 else ''
        r.append('  ' + db.replace('_', ' ').title() + ' last ring: ' + ding_date + ' ' + ding_time)
    r.append('')
    r.append('Controls:')
    r.append('/ring siren all - All sirens ON')
    r.append('/ring siren off - All sirens OFF')
    r.append('/ring motion - Motion status')
    r.append('/ring motion all on/off')
    r.append('/ring light on/off - Garden light')
    await u.message.reply_text('🔔 RING SECURITY' + NL + NL + NL.join(r))

async def cmd_lamps(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if ctx.args and len(ctx.args) >= 2:
        name = ctx.args[0].lower()
        action = ctx.args[1].lower()
        svc = "turn_on" if action == "on" else "turn_off"
        if name == "all":
            results = []
            for n, eid in LAMPS.items():
                r = await ha_svc("switch", svc, eid)
                results.append(n + ": " + r)
            await u.message.reply_text("💡 All lamps " + action + ":" + NL + NL.join(results))
        elif name in LAMPS:
            r = await ha_svc("switch", svc, LAMPS[name])
            await u.message.reply_text("💡 " + name.title() + " " + action + ": " + r)
        else:
            await u.message.reply_text("Unknown lamp. Available: " + ", ".join(LAMPS.keys()) + ", all")
        return
    r = []
    for name, eid in LAMPS.items():
        val = await ha_get(eid)
        state = val.split(": ", 1)[-1].strip() if ": " in val else val
        icon = "🟢" if state == "on" else "⚪" if state == "off" else "❓"
        r.append(icon + " " + name.title() + ": " + state)
    msg = "💡 DECORATIVE LAMPS" + NL + NL + NL.join(r) + NL + NL + "Control: /lamps [name|all] [on|off]"
    await u.message.reply_text(msg)

async def cmd_coffee(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if ctx.args and ctx.args[0].lower() == "off":
        r = await ha_svc("switch", "turn_off", "switch.table_mss305_main_channel")
        await u.message.reply_text("☕ Barista OFF: " + r)
    else:
        r = await ha_svc("switch", "turn_on", "switch.table_mss305_main_channel")
        await u.message.reply_text("☕ Barista ON: " + r)

async def cmd_toaster(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if ctx.args and ctx.args[0].lower() == "off":
        r = await ha_svc("switch", "turn_off", "switch.toaster_mss305_main_channel")
        await u.message.reply_text("🍞 Toaster OFF: " + r)
    else:
        r = await ha_svc("switch", "turn_on", "switch.toaster_mss305_main_channel")
        await u.message.reply_text("🍞 Toaster ON: " + r)

async def cmd_printer(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if ctx.args and ctx.args[0].lower() == "off":
        r = await ha_svc("switch", "turn_off", "switch.printer_mss310_main_channel")
        await u.message.reply_text("🖨️ Printer OFF: " + r)
    else:
        r = await ha_svc("switch", "turn_on", "switch.printer_mss310_main_channel")
        await u.message.reply_text("🖨️ Printer ON: " + r)

async def cmd_tapis(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if ctx.args and ctx.args[0].lower() == "off":
        r = await ha_svc("switch", "turn_off", "switch.tapis_mss305_main_channel")
        await u.message.reply_text("🏋️ Tapis OFF: " + r)
    else:
        r = await ha_svc("switch", "turn_on", "switch.tapis_mss305_main_channel")
        await u.message.reply_text("🏋️ Tapis ON: " + r)

# === ROUTINE COMMANDS ===
async def cmd_ambiance(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ambiance_lamps = ["console", "monkey", "totem", "hand", "office"]
    if ctx.args and ctx.args[0].lower() == "off":
        results = []
        for name in ambiance_lamps:
            r = await ha_svc("switch", "turn_off", LAMPS[name])
            results.append(name + ": " + r)
        r2 = await ha_svc("light", "turn_off", "light.foyer")
        results.append("foyer: " + r2)
        await u.message.reply_text("🎨 AMBIANCE OFF" + NL + NL + NL.join(results))
    else:
        results = []
        for name in ambiance_lamps:
            r = await ha_svc("switch", "turn_on", LAMPS[name])
            results.append(name + ": " + r)
        r2 = await ha_svc("scene", "turn_on", "scene.foyer_relax")
        results.append("foyer scene: " + r2)
        await u.message.reply_text("🎨 AMBIANCE ON" + NL + NL + NL.join(results))

async def cmd_movie(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if ctx.args and ctx.args[0].lower() == "off":
        results = []
        r = await ha_svc("switch", "turn_off", "switch.projector_socket_1")
        results.append("Projector OFF: " + r)
        for name in ["console", "monkey", "totem", "hand", "office"]:
            r = await ha_svc("switch", "turn_on", LAMPS[name])
            results.append(name + " ON: " + r)
        r2 = await ha_svc("scene", "turn_on", "scene.foyer_relax")
        results.append("Foyer relax: " + r2)
        await u.message.reply_text("🎬 MOVIE OFF" + NL + NL + NL.join(results))
    else:
        results = []
        r = await ha_svc("switch", "turn_on", "switch.projector_socket_1")
        results.append("Projector ON: " + r)
        for name in ["console", "monkey", "totem", "hand", "office"]:
            r = await ha_svc("switch", "turn_off", LAMPS[name])
            results.append(name + " OFF: " + r)
        r2 = await ha_svc("light", "turn_off", "light.foyer")
        results.append("Foyer OFF: " + r2)
        for eid in ["cover.blind_1", "cover.blind_2", "cover.blind_3"]:
            r = await ha_svc("cover", "close_cover", eid)
            results.append("Blind closed: " + r)
        await u.message.reply_text("🎬 MOVIE MODE ON" + NL + NL + NL.join(results))


async def cmd_model(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cid = u.effective_chat.id
    if ctx.args and ctx.args[0] == '1':
        current_model[cid] = FAST_MODEL
        await u.message.reply_text('Switched to fast model: ' + FAST_MODEL)
    elif ctx.args and ctx.args[0] == '2':
        current_model[cid] = DEFAULT_MODEL
        await u.message.reply_text('Switched to smart model: ' + DEFAULT_MODEL)
    else:
        m = current_model.get(cid, DEFAULT_MODEL)
        await u.message.reply_text('Current: ' + m + 'Use /model 1 (fast) or /model 2 (smart)')


async def cmd_clear(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    conversations[u.effective_chat.id] = []
    await u.message.reply_text('Conversation cleared.')


async def on_msg(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cid = u.effective_chat.id
    await u.message.chat.send_action('typing')
    reply = await ask(cid, u.message.text)
    result = await do_action(reply)
    if result:
        clean = reply.split('ACTION:')[0].strip()
        final = (clean + '' + result) if clean else result
    else:
        final = reply
    if len(final) > 4000:
        final = final[:4000] + '...'
    await u.message.reply_text(final)


# ============================================
# /strava command - Add before main()
# ============================================

async def cmd_strava(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    S = "sensor.strava_christopher_cala_"
    arg = ctx.args[0].lower() if ctx.args else ""

    async def g(sensor_id):
        try:
            async with httpx.AsyncClient() as c:
                r = await c.get(f"{HA_URL}/api/states/{sensor_id}", headers=HA_HEADERS, timeout=10)
                if r.status_code == 200:
                    val = r.json().get("state", "N/A")
                    return val if val != "unavailable" else "N/A"
                return "N/A"
        except Exception:
            return "N/A"

    def fmt_time(seconds_str):
        try:
            s = int(float(seconds_str))
            h = s // 3600
            m = (s % 3600) // 60
            sec = s % 60
            if h > 0:
                return f"{h}h{m:02d}m"
            return f"{m}m{sec:02d}s"
        except Exception:
            return seconds_str

    def fmt_dist(km_str):
        try:
            km = float(km_str)
            if km >= 1:
                return f"{km:.1f} km"
            return f"{int(km * 1000)} m"
        except Exception:
            return km_str

    # Activity type mapping
    types = {
        "row": ("rowing", "Rowing"),
        "rowing": ("rowing", "Rowing"),
        "vrow": ("virtual_row", "Virtual Row"),
        "run": ("run", "Run"),
        "ride": ("ride", "Ride"),
        "walk": ("walk", "Walk"),
        "hike": ("hike", "Hike"),
        "hiit": ("high_intensity_interval_training", "HIIT"),
    }

    emojis = {
        "rowing": "\U0001F6A3",
        "virtual_row": "\U0001F6A3",
        "run": "\U0001F3C3",
        "ride": "\U0001F6B4",
        "walk": "\U0001F6B6",
        "hike": "\U0001F97E",
        "high_intensity_interval_training": "\U0001F4AA",
    }

    # /strava stats - lifetime totals
    if arg == "stats":
        stats = []
        # All-time
        run_count = await g(S + "stats_all_run_count")
        run_dist = await g(S + "stats_all_run_distance")
        run_elev = await g(S + "stats_all_run_elevation_gain")
        run_time = await g(S + "stats_all_run_moving_time")
        ride_count = await g(S + "stats_all_ride_count")
        ride_dist = await g(S + "stats_all_ride_distance")
        ride_elev = await g(S + "stats_all_ride_elevation_gain")
        ride_time = await g(S + "stats_all_ride_moving_time")
        swim_count = await g(S + "stats_all_swim_count")
        swim_dist = await g(S + "stats_all_swim_distance")
        swim_time = await g(S + "stats_all_swim_moving_time")
        biggest_climb = await g(S + "stats_biggest_climb_elevation_gain")
        biggest_ride = await g(S + "stats_biggest_ride_distance")

        # YTD
        ytd_run_count = await g(S + "stats_ytd_run_count")
        ytd_run_dist = await g(S + "stats_ytd_run_distance")
        ytd_ride_count = await g(S + "stats_ytd_ride_count")
        ytd_swim_count = await g(S + "stats_ytd_swim_count")

        msg = "\U0001F3C6 STRAVA LIFETIME STATS" + NL + NL
        msg += "\U0001F3C3 Running" + NL
        msg += f"  {run_count} runs | {fmt_dist(run_dist)} | {fmt_time(run_time)}" + NL
        msg += f"  Elevation: {run_elev} m" + NL + NL
        msg += "\U0001F6B4 Cycling" + NL
        msg += f"  {ride_count} rides | {fmt_dist(ride_dist)} | {fmt_time(ride_time)}" + NL
        msg += f"  Elevation: {ride_elev} m" + NL + NL
        msg += "\U0001F3CA Swimming" + NL
        msg += f"  {swim_count} swims | {fmt_dist(swim_dist)} | {fmt_time(swim_time)}" + NL + NL
        msg += "\U0001F947 Records" + NL
        msg += f"  Biggest climb: {biggest_climb} m" + NL
        msg += f"  Longest ride: {fmt_dist(biggest_ride)}" + NL + NL
        msg += "\U0001F4C5 2026 YTD" + NL
        msg += f"  \U0001F3C3 {ytd_run_count} runs | {fmt_dist(ytd_run_dist)}" + NL
        msg += f"  \U0001F6B4 {ytd_ride_count} rides" + NL
        msg += f"  \U0001F3CA {ytd_swim_count} swims"
        await u.message.reply_text(msg)
        return

    # /strava [type] - specific activity detail
    if arg in types:
        prefix, label = types[arg]
        emoji = emojis.get(prefix, "\U0001F3C5")
        name = await g(S + prefix)
        date = await g(S + prefix + "_date")
        cal = await g(S + prefix + "_calories")
        avg_hr = await g(S + prefix + "_average_heartrate")
        max_hr = await g(S + prefix + "_max_heartrate")
        elapsed = await g(S + prefix + "_elapsed_time")
        dist = await g(S + prefix + "_distance")
        pace = await g(S + prefix + "_pace")
        power = await g(S + prefix + "_power")
        cadence = await g(S + prefix + "_average_cadence")
        kudos = await g(S + prefix + "_kudos")
        elev = await g(S + prefix + "_elevation_gain")
        device = await g(S + prefix + "_device_info")
        gear = await g(S + prefix + "_gear_name")

        if name == "N/A":
            await u.message.reply_text(f"No recent {label} activity found.")
            return

        msg = f"{emoji} LAST {label.upper()}: {name}" + NL + NL
        msg += f"\U0001F4C5 {date}" + NL
        msg += f"\U000023F1 Duration: {fmt_time(elapsed)}" + NL
        if dist != "N/A" and dist != "0":
            msg += f"\U0001F4CF Distance: {fmt_dist(dist)}" + NL
        if avg_hr != "N/A" and avg_hr != "unknown":
            msg += f"\U00002764 HR: {avg_hr} avg / {max_hr} max" + NL
        if cal != "N/A" and cal != "unknown":
            msg += f"\U0001F525 Calories: {cal}" + NL
        if pace != "N/A" and pace != "0:00" and pace != "unknown":
            msg += f"\U000026A1 Pace: {pace}" + NL
        if power != "N/A" and power != "unknown":
            msg += f"\U0001F4A5 Power: {power} W" + NL
        if cadence != "N/A" and cadence != "unknown":
            msg += f"\U0001F504 Cadence: {cadence}" + NL
        if elev != "N/A" and elev != "0":
            msg += f"\U000026F0 Elevation: {elev} m" + NL
        if gear != "N/A" and gear != "unknown":
            msg += f"\U00002699 Gear: {gear}" + NL
        msg += f"\U0001F44D Kudos: {kudos}" + NL
        msg += f"\U0001F4F1 Device: {device}"
        await u.message.reply_text(msg)
        return

    # /strava (no args) - recent activity + quick summary
    name = await g(S + "recent_activity")
    date = await g(S + "recent_activity_date")
    cal = await g(S + "recent_activity_calories")
    avg_hr = await g(S + "recent_activity_average_heartrate")
    max_hr = await g(S + "recent_activity_max_heartrate")
    elapsed = await g(S + "recent_activity_elapsed_time")
    kudos = await g(S + "recent_activity_kudos")
    device = await g(S + "recent_activity_device_info")

    msg = "\U0001F3C5 STRAVA - Recent Activity" + NL + NL
    msg += f"\U0001F3C6 {name}" + NL
    msg += f"\U0001F4C5 {date}" + NL
    msg += f"\U000023F1 {fmt_time(elapsed)}" + NL
    if avg_hr != "N/A" and avg_hr != "unknown":
        msg += f"\U00002764 HR: {avg_hr} avg / {max_hr} max" + NL
    msg += f"\U0001F525 {cal} cal" + NL
    msg += f"\U0001F44D {kudos} kudos | \U0001F4F1 {device}" + NL + NL

    # Quick last activity per type
    msg += "Last by type:" + NL
    for key, (prefix, label) in [("row", ("rowing", "Row")), ("run", ("run", "Run")), ("ride", ("ride", "Ride")), ("walk", ("walk", "Walk")), ("hike", ("hike", "Hike"))]:
        aname = await g(S + prefix)
        adate = await g(S + prefix + "_date")
        emoji = emojis.get(prefix, "")
        if aname != "N/A":
            short_date = adate[:10] if adate != "N/A" else "?"
            msg += f"  {emoji} {label}: {aname} ({short_date})" + NL

    msg += NL + "Use /strava [row|run|ride|walk|hike|hiit|vrow|stats]"
    await u.message.reply_text(msg)

async def cmd_pi(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    r = []

    # CPU Temperature
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            temp = int(f.read().strip()) / 1000
        if temp > 75:
            icon = "\U0001F525"
        elif temp > 60:
            icon = "\U0001F7E0"
        else:
            icon = "\U0001F7E2"
        r.append(f"{icon} CPU Temp: {temp:.1f} C")
    except Exception:
        r.append("CPU Temp: N/A")

    # CPU Usage
    try:
        load1, load5, load15 = os.getloadavg()
        cpu_count = os.cpu_count() or 4
        pct = (load1 / cpu_count) * 100
        r.append(f"\U0001F4BB CPU: {pct:.0f}% (load {load1:.1f} / {load5:.1f} / {load15:.1f})")
        r.append(f"\U00002699 Cores: {cpu_count}")
    except Exception:
        r.append("CPU: N/A")

    # RAM
    try:
        with open("/proc/meminfo") as f:
            lines = f.readlines()
        mem = {}
        for line in lines:
            parts = line.split()
            if parts in ("MemTotal:", "MemAvailable:", "SwapTotal:", "SwapFree:"):
                mem[parts] = int(parts)
        total = mem.get("MemTotal:", 0) / 1024 / 1024
        avail = mem.get("MemAvailable:", 0) / 1024 / 1024
        used = total - avail
        swap_total = mem.get("SwapTotal:", 0) / 1024 / 1024
        swap_free = mem.get("SwapFree:", 0) / 1024 / 1024
        swap_used = swap_total - swap_free
        pct_ram = (used / total * 100) if total > 0 else 0
        r.append(f"\U0001F4BE RAM: {used:.1f} / {total:.1f} GB ({pct_ram:.0f}%)")
        r.append(f"\U0001F504 Swap: {swap_used:.1f} / {swap_total:.1f} GB")
    except Exception:
        r.append("RAM: N/A")

    # Disk - SD Card
    try:
        st = os.statvfs("/")
        total_gb = (st.f_blocks * st.f_frsize) / (1024**3)
        free_gb = (st.f_bavail * st.f_frsize) / (1024**3)
        used_gb = total_gb - free_gb
        r.append(f"\U0001F4C0 SD Card: {used_gb:.1f} / {total_gb:.1f} GB")
    except Exception:
        r.append("SD Card: N/A")

    # Disk - NVMe SSD
    try:
        st = os.statvfs("/mnt/ssd")
        total_gb = (st.f_blocks * st.f_frsize) / (1024**3)
        free_gb = (st.f_bavail * st.f_frsize) / (1024**3)
        used_gb = total_gb - free_gb
        r.append(f"\U0001F680 NVMe SSD: {used_gb:.1f} / {total_gb:.1f} GB")
    except Exception:
        r.append("NVMe SSD: N/A")

    # Uptime
    try:
        with open("/proc/uptime") as f:
            up_seconds = float(f.read().split())
        days = int(up_seconds // 86400)
        hours = int((up_seconds % 86400) // 3600)
        mins = int((up_seconds % 3600) // 60)
        r.append(f"\U000023F0 Uptime: {days}d {hours}h {mins}m")
    except Exception:
        r.append("Uptime: N/A")

    # Ollama status
    try:
        async with httpx.AsyncClient() as c:
            resp = await c.get("http://localhost:11434/api/ps", timeout=5)
            if resp.status_code == 200:
                models = resp.json().get("models", [])
                if models:
                    names = [m.get("name", "?") for m in models]
                    r.append(f"\U0001F916 Ollama: {len(models)} model(s) loaded")
                    for m in models:
                        name = m.get("name", "?")
                        size_gb = m.get("size", 0) / (1024**3)
                        r.append(f"  - {name} ({size_gb:.1f} GB)")
                else:
                    r.append("\U0001F916 Ollama: running (no models loaded)")
            else:
                r.append("\U0001F916 Ollama: error")
    except Exception:
        r.append("\U0001F916 Ollama: not reachable")

    # Network
    try:
        hostname = subprocess.check_output(["hostname", "-I"], timeout=5).decode().strip()
        ips = hostname.split()
        local_ip = ips if ips else "N/A"
        r.append(f"\U0001F310 IP: {local_ip}")
    except Exception:
        r.append("IP: N/A")

    msg = "\U0001F4DF RASPBERRY PI 5 STATUS" + NL + NL + NL.join(r)
    await u.message.reply_text(msg)


# ============================================
# /spotify command
# ============================================

async def cmd_spotify(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    SPEAKERS = {
        "gym": "notify.echo_gym_speak",
        "pop": "notify.echo_pop_christopher_speak",
        "show": "notify.echo_show_nestor_speak",
        "studio1": "notify.echo_studio_1_speak",
        "studio2": "notify.echo_studio_2_speak",
        "studio": "notify.echo_studio_1_speak",
    }
    if not ctx.args or len(ctx.args) < 2:
        msg = "\U0001F3B5 SPOTIFY" + NL + NL
        msg += "Usage: /spotify [room] [song/playlist]" + NL + NL
        msg += "Rooms:" + NL
        msg += "  gym - Echo Gym" + NL
        msg += "  pop - Echo Pop" + NL
        msg += "  show - Echo Show" + NL
        msg += "  studio1 - Echo Studio 1" + NL
        msg += "  studio2 - Echo Studio 2" + NL + NL
        msg += "Controls:" + NL
        msg += "  /spotify [room] pause" + NL
        msg += "  /spotify [room] next" + NL
        msg += "  /spotify [room] stop" + NL
        msg += "  /spotify [room] louder" + NL
        msg += "  /spotify [room] softer" + NL + NL
        msg += "Examples:" + NL
        msg += "  /spotify gym chill vibes" + NL
        msg += "  /spotify studio jazz playlist" + NL
        msg += "  /spotify show pause"
        await u.message.reply_text(msg)
        return

    room = ctx.args.lower()
    action = " ".join(ctx.args[1:]).lower()

    if room not in SPEAKERS:
        await u.message.reply_text("Unknown room. Use: gym, pop, show, studio1, studio2")
        return

    entity = SPEAKERS[room]
    controls = {
        "pause": "pause",
        "stop": "stop",
        "next": "next",
        "skip": "next",
        "previous": "previous",
        "prev": "previous",
        "louder": "volume up",
        "softer": "volume down",
        "loud": "set volume to 8",
        "quiet": "set volume to 3",
    }

    if action in controls:
        command = controls[action]
    else:
        command = f"play {action} on Spotify"

    try:
        async with httpx.AsyncClient() as c:
            r = await c.post(
                f"{HA_URL}/api/services/notify/send_message",
                headers=HA_HEADERS,
                json={"entity_id": entity, "message": command},
                timeout=10
            )
            if r.status_code == 200:
                emoji = "\U0001F3B5" if action not in controls else "\U00002705"
                await u.message.reply_text(f"{emoji} Sent to {room}: {command}")
            else:
                await u.message.reply_text(f"Error: HTTP {r.status_code}")
    except Exception as e:
        await u.message.reply_text(f"Error: {str(e)}")


# ============================================
# /tv command
# ============================================

async def cmd_tv(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    TVS = {
        "1": ("notify.echo_show_nestor_speak", "Fire TV 1"),
        "2": ("notify.echo_pop_christopher_speak", "Fire TV 2"),
        "3": ("notify.echo_gym_speak", "Fire TV 3"),
        "salon": ("notify.echo_studio_1_speak", "Salon TV"),
    }
    if not ctx.args or len(ctx.args) < 2:
        msg = "\U0001F4FA TV CONTROL" + NL + NL
        msg += "Usage: /tv [device] [app/action]" + NL + NL
        msg += "Devices:" + NL
        msg += "  1 - Fire TV 1 (via Echo Show)" + NL
        msg += "  2 - Fire TV 2 (via Echo Pop)" + NL
        msg += "  salon - Salon TV (via Studio)" + NL + NL
        msg += "Apps:" + NL
        msg += "  /tv 1 netflix" + NL
        msg += "  /tv 1 prime" + NL
        msg += "  /tv 1 youtube" + NL
        msg += "  /tv 1 disney" + NL + NL
        msg += "Controls:" + NL
        msg += "  /tv 1 pause" + NL
        msg += "  /tv 1 play" + NL
        msg += "  /tv 1 off"
        await u.message.reply_text(msg)
        return

    device = ctx.args.lower()
    action = " ".join(ctx.args[1:]).lower()

    if device not in TVS:
        await u.message.reply_text("Unknown device. Use: 1, 2, 3, salon")
        return

    entity, name = TVS[device]
    apps = {
        "netflix": "open Netflix on Fire TV",
        "prime": "open Prime Video on Fire TV",
        "youtube": "open YouTube on Fire TV",
        "disney": "open Disney Plus on Fire TV",
        "pause": "pause Fire TV",
        "play": "resume Fire TV",
        "off": "turn off Fire TV",
        "on": "turn on Fire TV",
    }

    if action in apps:
        command = apps[action]
    else:
        command = f"play {action} on Fire TV"

    try:
        async with httpx.AsyncClient() as c:
            r = await c.post(
                f"{HA_URL}/api/services/notify/send_message",
                headers=HA_HEADERS,
                json={"entity_id": entity, "message": command},
                timeout=10
            )
            if r.status_code == 200:
                emoji = "\U0001F4FA"
                await u.message.reply_text(f"{emoji} Sent to {name}: {command}")
            else:
                await u.message.reply_text(f"Error: HTTP {r.status_code}")
    except Exception as e:
        await u.message.reply_text(f"Error: {str(e)}")





def main():
    app = Application.builder().token(BOT_TOKEN).build()
    for c, f in [("start", cmd_start), ("ha", cmd_ha), ("temps", cmd_temps),
        ("cameras", cmd_cameras), ("lights", cmd_lights), ("security", cmd_security),
        ("plugs", cmd_plugs), ("trains", cmd_trains), ("washing", cmd_washing),
        ("whoop", cmd_whoop), ("system", cmd_system), ("weather", cmd_weather),
        ("network", cmd_network), ("tracking", cmd_tracking), ("shopping", cmd_shopping),
        ("air", cmd_air), ("indoor", cmd_indoor), ("outdoor", cmd_outdoor),
        ("presence", cmd_presence), ("status", cmd_status),
        ("gate", cmd_gate), ("blinds", cmd_blinds), ("projector", cmd_projector),
        ("mower", cmd_mower), ("vacuum", cmd_vacuum), ("climate", cmd_climate),
        ("alexa", cmd_alexa), ("scenes", cmd_scenes), ("ring", cmd_ring),
        ("lamps", cmd_lamps), ("coffee", cmd_coffee), ("toaster", cmd_toaster),
        ("printer", cmd_printer), ("tapis", cmd_tapis),
        ("ambiance", cmd_ambiance), ("movie", cmd_movie),
        ("morning", cmd_morning), ("goodnight", cmd_goodnight),('spotify', cmd_spotify),
        ('tv', cmd_tv),
        ("away", cmd_away), ("home", cmd_home),('strava', cmd_strava),
        ("model", cmd_model),('pi', cmd_pi), ("clear", cmd_clear)]:
        app.add_handler(CommandHandler(c, f))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_msg))
    print('Bot started: ' + DEFAULT_MODEL + ' + Full Home Assistant integration')
    print('Commands: /start /ha /temps /cameras /lights /security /model /clear')
    app.run_polling()


if __name__ == '__main__':
    main()

