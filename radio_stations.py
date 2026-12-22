"""Reviewed direct radio streams. The public search directory never supplies player URLs."""
import json

STATIONS = {
    "midnight": dict(name="Midnight Radio", site="https://midnightradio.cloud/",
                     stream="https://radio.midnightradio.cloud/listen/midnight-radio/radio.mp3",
                     color="#b694ff", accent="#fda0d1", genre="Deep house"),
    "ltbr": dict(name="LTBR FM", site="https://www.ltbr.fm/",
                 stream="https://stream.ltbr.fm/live",
                 color="#65e9b3", accent="#e8f897", genre="Reggae · Dub"),
    "airfm": dict(name="Air FM", site="https://airwave.lk/",
                  stream="https://airfm.airstudio.lk/listen/air_fm/radio.mp3",
                  color="#66d8ff", accent="#8ba0ff", genre="Pop"),
    "sidewinder": dict(name="Radio Sidewinder", site="https://www.radiosidewinder.com/",
                       stream="https://radiosidewinder.out.airtime.pro/radiosidewinder_b",
                       color="#ff91c6", accent="#f4acff", genre="Space · Electronic"),
    "oldforge": dict(name="Old Forge Global", site="https://oldforge.tech/radio/",
                     stream="https://radio.oldforge.tech/listen/global/radio.mp3",
                     color="#ffd376", accent="#ffa887", genre="Classical · Piano"),
    "ericade": dict(name="ericade.radio", site="https://ericade.radio/",
                    stream="https://radio.ericade.net/sc/stream/1/",
                    color="#b4f57b", accent="#52e7eb", genre="Chiptune · Retro"),
    "mdk": dict(name="MDK Space Radio", site="https://radio.mdkband.com/",
                stream="https://radio.mdkband.com/stream.mp3",
                color="#ff9075", accent="#ffb9b0", genre="Glitch · Techno",
                credit="MDK", license="3.0"),
    "sinfonia": dict(name="Sinfonia Technica", site="https://sinfonia-technica.com/",
                     stream="https://sinfonia-technica.com/radio",
                     color="#5ae0dc", accent="#aaa8ff", genre="Classical × Techno",
                     credit="Wolfgang Ruthner", license="4.0"),
}

MEDIA_SOURCES = "".join(" " + channel["stream"] for channel in STATIONS.values())
CATALOG = json.dumps(STATIONS, ensure_ascii=False, separators=(",", ":"))
