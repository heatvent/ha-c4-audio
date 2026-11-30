"""Constants for the Control4 Audio integration."""

DOMAIN = "c4_audio"
PLATFORMS = ["media_player", "number", "select", "sensor", "switch", "button"]

# Fired when a zone changed and Home Assistant did not ask for it (Control4, keypad, ...).
EVENT_EXTERNAL_CHANGE = "c4_audio_external_change"

DEFAULT_PORT = 8750
DEFAULT_POLL_INTERVAL = 15
DEFAULT_ACTIVE_POLL_INTERVAL = 5
DEFAULT_UDP_TIMEOUT = 1.5
DEFAULT_ON_VOLUME = 10
DEFAULT_MAX_VOLUME = 100

CONF_MODEL = "model"
CONF_ZONE_NAMES = "zone_names"
CONF_ZONES = "zones"
CONF_SOURCE_NAMES = "source_names"
CONF_ON_VOLUME = "on_volume"
CONF_MAX_VOLUME = "max_volume"
CONF_POLL_INTERVAL = "poll_interval"
CONF_ACTIVE_POLL_INTERVAL = "active_poll_interval"
CONF_UDP_TIMEOUT = "udp_timeout"
CONF_ENABLE_EQ = "enable_eq"
CONF_REMEMBER_SOURCE = "remember_source"
CONF_EXPERIMENTAL = "experimental_controls"
# Opt-in groups of settings entities (all in the device page's Configuration section).
CONF_ZONE_LIMITS = "zone_volume_limits"  # a max volume per zone, kept in Home Assistant
CONF_AMP_SETTINGS = "amp_settings"  # chassis settings, e.g. power save on 4-zone amps
CONF_ADVANCED_EQ = "advanced_eq"  # per zone: 5-band parametric EQ and shelf frequencies
CONF_IDENT = "ident"

# Amp options from the audio switch support dropped after 1.0.13; migration strips them.
REMOVED_OPTIONS = ("switch_entry_id", "switch_feeds")

# Extra tries after a lost reply. Every GET, and every SET sent here, is safe to repeat.
GET_RETRIES = 2
SET_RETRIES = 2
# Polls in a row that must fail before the chassis is marked unavailable.
MAX_FAILED_POLLS = 3
# Zones in a row that must fail before All on / All off gives up on the chassis.
MAX_FAILED_ZONES = 2

# Control4's own driver sends at most one volume step per 250 ms (throttled_vol_ms_rate).
VOLUME_INTERVAL_S = 0.25

BALANCE_LIMIT = 10

# Advanced EQ (decoded against Composer Pro on a C4-8AMP1-B, firmware 03.24.45).
# c4.amp.eq {zone} holds five bands, each "GGFFQQ": gain (signed dB), frequency
# index and Q index. Frequencies are the 1/3-octave series, index 0 = 20 Hz.
EQ_FREQUENCIES = (
    "20 Hz", "25 Hz", "31.5 Hz", "40 Hz", "50 Hz", "63 Hz", "80 Hz", "100 Hz", "125 Hz",
    "160 Hz", "200 Hz", "250 Hz", "315 Hz", "400 Hz", "500 Hz", "630 Hz", "800 Hz", "1 kHz",
    "1.25 kHz", "1.6 kHz", "2 kHz", "2.5 kHz", "3.15 kHz", "4 kHz", "5 kHz", "6.3 kHz",
    "8 kHz", "10 kHz", "12.5 kHz", "16 kHz", "20 kHz",
)
EQ_Q_VALUES = (
    "0.5", "0.6", "0.7", "0.8", "0.9", "1.0", "2.0", "3.0", "4.0", "5.0", "6.0", "7.0", "8.0", "9.0", "10.0",
)
EQ_BANDS = 5
EQ_GAIN_MIN = -24
EQ_GAIN_MAX = 6
# Composer's choices for the shelving filters (indexes into EQ_FREQUENCIES).
BASS_FREQ_RANGE = range(3, 14)  # 40-400 Hz
TREBLE_FREQ_RANGE = range(20, 30)  # 2-16 kHz
# Composer's "Reset to Defaults".
EQ_DEFAULT_BANDS = ((0, 6, 5), (0, 8, 5), (0, 11, 5), (0, 17, 5), (0, 23, 5))
BASS_FREQ_DEFAULT = 8  # 125 Hz
TREBLE_FREQ_DEFAULT = 24  # 5 kHz
INPUT_GAIN_MIN = -6  # dB. Both amps keep a positive level at 0.

# Serial-over-UDP framing used by C4 Ethernet audio hardware.
CMD_PREFIX_SET = "0s"
CMD_PREFIX_GET = "0g"
REPLY_PREFIX = "0r"
STATUS_PREFIX = "0t"
REJECTED = ("n01", "e00")
# A 4-zone amp in power-save standby answers a settings SET with this and ignores it.
ASLEEP = "v01"

VOLUME_OFFSET = 155  # percent 0 → hex 9b

SKIP_NAME = "-"

MODEL_8AMP1 = "c4_8amp1_b"
MODEL_AMP108 = "c4_amp108_1b"
MODEL_AMP16 = "c4_16amp3_b"

MODELS = {
    MODEL_AMP16: {
        "name": "C4-16AMP3-B (8-zone speaker amp)",
        "default_title": "Control4 8-Zone Amp",
        "zones": 8,
        "inputs": 8,
        "wake_power_save": False,
        "digital_inputs": False,
    },
    MODEL_8AMP1: {
        "name": "C4-8AMP1-B (4-zone amp)",
        "default_title": "Control4 4-Zone Amp",
        "zones": 4,
        "inputs": 4,
        "wake_power_save": True,
        "digital_inputs": True,
    },
    MODEL_AMP108: {
        "name": "C4-AMP108-1B (4-zone amp)",
        "default_title": "Control4 4-Zone Amp",
        "zones": 4,
        "inputs": 8,
        "wake_power_save": True,
        "digital_inputs": True,
    },
}
