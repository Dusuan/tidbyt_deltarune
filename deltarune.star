load("encoding/base64.star", "base64")
load("render.star", "render")
load("schema.star", "schema")
load("time.star", "time")

PARTY_WALK_B64 = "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"
LANCER_BIKE_B64 = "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"
HIGHFIVE_B64 = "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"
KRIS_IDLE_B64 = "R0lGODlhEQASAIMAAAAAAAsLO/KhoUgBLsfj8mp7xHX77esAlf/X14MVWgAAAAAAAAAAAAAAAAAAAAAAACH/C05FVFNDQVBFMi4wAwEAAAAh+QQJDQAAACwAAAAAEQASAAAIggABAAhAMIDAgwgPFlyYEOHChw0FPmR4cAACBAMmFiCIUMDFjAUNiDRgUOAAjxgHBhi5sqRFATAlEjxQ8CACmAMcHtjJEQBMATkVFjiwMcCABD8b7iRK8ujJiCoJBCBA4GgCqCoJUgUQNCJErFlVgh1IQGCBsmALFBi4cexZrWgjBgQAIfkECQ0AAAAsAAAAABEAEgCDAAAACws7SAEu/9fXanvEx+Pydfvt8qGh6wCVgxVaAAAAAAAAAAAAAAAAAAAAAAAACIYAAQAIQJCgwIMIBRZcGCAhQoYFHSqEGPGggAEDCBooSIBAQ4sYBwwsaKDkR4EhRZLcGMDAwQMDDhwQMLGjQYEXZT5EgIAAggI4Y9I8GIBnxwIBEuQcipBny40CEsyUOBAp0qhKqY4MgDSAAKYJGWol2vDm2AIEqp6UGMAjgI5jqwIlgJRqQAAh+QQJDQAAACwAAAAAEgASAIMAAAALCzvyoaFIAS5qe8R1++3H4/L/19eDFVrrAJUAAAAAAAAAAAAAAAAAAAAAAAAIhQABCAxAkKDAgwgPFlyYMOHChw0HPmR4cMCBAwMmEiBg8KCAiwMALCxAskCAih8xiiRYMoBJgRYFyFQYYGPBgwdkhhxIIIFPjicByBSwUyJBoAMQDI0oEgDJAEkHCGA60EAAAwaSIqC6kiBWAEUjQuTadSVZkQYEEkhLdqNIjmfXemUbMSAAIfkECQ0AAAAsAAAAABIAEgCDAAAACws7SAEuanvE8qGhdfvt/9fXx+PygxVa6wCVAAAAAAAAAAAAAAAAAAAAAAAACIUAAQgMILCgwYMDAyhciNDgwocKGyaEGNGggIsUAwyoKJCAAQMCAEDcOMCiR5AiFQ4owLIAwY4EYoZMqbFlQY8yEw5IkGBnQQEGYh5U2HPjRaAEZiLUqFAAgqBKlwYocGAAAgRRl5I8cBGBxIkMvyZMKXbgAYIBDpQFMEAtgLNr26p82TAgACH5BAkNAAAALAAAAAASABIAgwAAAAsLO0gBLmp7xPKhoXX77f/X18fj8usAlYMVWgAAAAAAAAAAAAAAAAAAAAAAAAiKAAEIDCCwoMGDAwMoXIjw4MKHBBsCgPjwoICLEyEOUGiQgAEDAigOGGlQgEeQCQMUWFkgIgACMAkIyKhwAMuCHmHOLDhyJIKCAgzANBgAgdGRAS4GlYkwwACjCgUkELqzocICBwYkSFDV6sYBBy4mkJiSIdmEGc8OPEAwwAG1AMAKZAsXbE2XCAMCACH5BAkNAAAALAAAAAARABIAgwAAAAsLO0gBLvKhoXX77Wp7xOsAlf/X18fj8oMVWgAAAAAAAAAAAAAAAAAAAAAAAAiAAAEACCCwoMGDAgMoXIjQ4MKHBBsOhMjQoAABFCsKFHCgo0ICCwuANDig44GJAQioVFmQ44CXKEWqjOhygICCCg0YUFjwpc2EAQro3Bngos+DAYYWCJpAAMyGHxUKaHpTYoECCLJOrYqQokScD7/iLIBSbAAEBM+KHXgVQNavAQEAOw=="
SUSIE_IDLE_B64 = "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"
RALSEI_IDLE_B64 = "R0lGODlhDQATAIIAAAAAAAAAADhwXk3MjvYOl////wAAAAAAACH/C05FVFNDQVBFMi4wAwEAAAAh+QQJDQAAACwAAAAADQATAAAIcQABCAQQIICAAQIKDhyIcIDDhAIGHnT4sGAAhhUtXlyYsKBDjws9DghQYOSAgRo1IgyZ0iJBgzA7ChBA4CIBAjNp3tx5MUBNiztxLiQ4E+HMoQByjjSI0mBRkyMlKqW4EuXBiR+RymSqdSNXjlxzAggIACH5BAkNAAAALAAAAAANABMAggAAAAAAADhwXk3MjvYOl////wAAAAAAAAhyAAEIBBAggIABAgoOHIhwgMOEAgYedPiwYACJFS0aXJiwoEOPCz0OCFBg5ICBGjUiDJnSYkQAEA26JFCQAAGINnPSDJDTos6XBAkKODgUqMShIzcKLFj048ejSCmuREm04ciFAjsyxZr1olCuELMOBRAQACH5BAkNAAAALAAAAAANABMAggAAAAAAADhwXk3MjvYOl////wAAAAAAAAhzAAEIBBAggIABAgoOHIhwgMMBBgcGeOgwYUSBExEW3ChgocWMBQcsDAmxAESRGDeqRDhSpcqOAD5aFCCAQACCBGjWJMCTZ8GeG3vmTEmQJkKaC4saLQhTqc6TECU+pdiU4MSDB6Mm/Xhx682iSWNe1AkgIAAh+QQJDQABACwAAAAADAATAIIAAAAAAAA4cF5NzI72Dpf///8AAAAAAAAIcgADCAQAQMCAAQIACFwI4KBDAQkDEHR4kKCAgQchErR4ceDGAQ0VCkzYEOTBAiM3hjTZkaTKjRILWiwogAAAAgQg1sTJc6dKnjhFDjSIEORCiRBBGhRJM2nCg0N1UjQasyRCiEeHysw6NEDCjgwLjrwYEAAh+QQJDQABACwAAAAADAATAIIAAAAAAAA4cF5NzI72Dpf///8AAAAAAAAIcAADCAQAQMCAAQIACFwI4KBDAQkDFHR4kKCAgQchErR4ceDGAQ0VCkzYEOTBAgw/hkQ4cqPLggAIwIQJUSYBAhAF3Nx5U6JLnTtFDjSIEORCiRBBGhRZMCfCkkOdUmQ6MSPEox5hYh0aIGHHlB2vBgQAOw=="
LANCER_DANCE_B64 = "R0lGODlhDgARAIIAAAAAAAAAAFWFvf///zIyMgAAAAAAAAAAACH/C05FVFNDQVBFMi4wAwEAAAAh+QQJDgAAACwAAAAADgARAAAIcgABBAgAoGAAAQgPEgSQsGDCgQcFIhQwkCLEiBMFDAiw8SLFiQNCioT4EeEAjRc3lkQZgMBJkQQYCjBIgIDCkDFNtpxYMyRBnQR4ugwpEGJNATVtaizItKXNnRSZNh2qdKFUgT6vXm05QOvWqF6bNmQaEAAh+QQJDgAAACwAAAAADgARAIIAAAAAAABVhb3///8yMjIAAAAAAAAAAAAIawABCBxIMICAAAQBIFQooOFBgQYDIHQosSFEigclVhxo8OAAjRUXKhxAkqTGhwNNavyIEmIAAgMElCSgUOFLAg0lEiAwUeZLhztNMvy4s+FOmAMSHj0aMaFCpDxbFhTqlCPMqgWlVu0oEkBAACH5BAkOAAAALAAAAAAOABEAggAAAAAAAFWFvTIyMv///wAAAAAAAAAAAAhxAAEIHEgwgIAAAgMgRAjAoICHDB0KAPDwoMOBFQ0q3DgR40ECGxUeHBgAJIGTHBk2RLkR5EiSAQYQEHCSwICGDWMOgKgT4UOQOx8OkAmyIU2dQoeeJAhgqNMBGpk2JAr1JdOSRaWSlKm1oNWuDlUCCAgAIfkECQ4AAAAsAAAAAA4AEQCCAAAAAAAAVYW9MjIy////AAAAAAAAAAAACG4AAQgcSDCAgAAECwpYeDChQIYBDAoQGBGhwYoRJ0o8GIAAxosAGHokQLJiQwAGS1b0eJJigAEEBJAkMAAlypcDFkYcMADhQo85F/IsiVImTqFDCSTkybRny4EvSTpF6LCjR4cFYWJVSHVr0acBAQAh+QQJHAAAACwAAAAADgARAIIAAAAAAABVhb3///8yMjIAAAAAAAAAAAAIbgABCBxIMICAAAQLClh4sKBAhgEMCnh4MGLFiAYBSBQwIEBHjAYRWhxAkiTGhgI9fozYEWXKAAQGcCRJQKNGmAQWRiRAAOHCjjkX8jSpkSNOoUMHJOTJtKfLgTBphkyYkihVqDGvKkSoNaVOggEBADs="
SAVE_STAR_B64 = "R0lGODlhBwAHAIEAAAAAAP/XAP//3P///yH/C05FVFNDQVBFMi4wAwEAAAAh+QQJDwAAACwAAAAABwAHAAAIHQABCAwgsCAAggYBCCgYIICAAQIaFlyYEKFBiwEBACH5BAkPAAAALAAAAAAHAAcAgQAAAP//3P/XAAAAAAgaAAEIHChQwECDAgMAUEiQ4UCFDhECkEgQQEAAIfkECQ8AAAAsAAAAAAcABwCBAAAA/9cA///cAAAACBkAAQgcSDAAQQABBBgUmFCAwoEJF0I8eDAgACH5BAkPAAAALAAAAAAHAAcAgQAAAP/XAOuMFP///wgeAAEIFCCwIIAABg8GQAhAwMIBCwkqZFiQYkGJAAICADs="
RED_HEART_B64 = "R0lGODlhBwAHAIEAAP8AAAAAAP9kZAAAACH/C05FVFNDQVBFMi4wAwEAAAAh+QQJHgABACwAAAAABwAHAAAIGgADAAAgkCAAAQMTKkxYkGGAhg8jEoxI8WFAACH5BAkeAAEALAAAAAAHAAcAgf8AAAAAAP9kZP+0tAgbAAMAACCQIAABAxMqTFhwwMAAEBlCjDix4sSAADs="

# Decoded image assets
PARTY_WALK = base64.decode(PARTY_WALK_B64)
LANCER_BIKE = base64.decode(LANCER_BIKE_B64)
HIGHFIVE = base64.decode(HIGHFIVE_B64)
KRIS_IDLE = base64.decode(KRIS_IDLE_B64)
SUSIE_IDLE = base64.decode(SUSIE_IDLE_B64)
RALSEI_IDLE = base64.decode(RALSEI_IDLE_B64)
LANCER_DANCE = base64.decode(LANCER_DANCE_B64)
SAVE_STAR = base64.decode(SAVE_STAR_B64)
RED_HEART = base64.decode(RED_HEART_B64)

BG_COLOR = "#120c22"

def render_clock_badge(now, time_format):
    if time_format == "24h":
        time_str = now.format("15:04")
    else:
        time_str = now.format("3:04")

    return render.Row(
        cross_align = "center",
        children = [
            render.Image(src = SAVE_STAR),
            render.Box(width = 2, height = 1),
            render.Text(content = time_str, font = "tom-thumb", color = "#ffe144"),
        ],
    )

def render_party_scene(now, show_clock, time_format):
    header = None
    if show_clock:
        header = render.Padding(
            pad = (2, 1, 0, 0),
            child = render_clock_badge(now, time_format),
        )
    else:
        header = render.Padding(
            pad = (2, 1, 0, 0),
            child = render.Image(src = SAVE_STAR),
        )

    return render.Stack(
        children = [
            render.Image(src = PARTY_WALK),
            header,
        ],
    )

def render_lancer_joyride(now, show_clock, time_format):
    time_widget = render_clock_badge(now, time_format) if show_clock else render.Text(content = "DARK JACK", font = "tom-thumb", color = "#ffffff")
    return render.Stack(
        children = [
            render.Box(color = BG_COLOR, width = 64, height = 32),
            render.Row(
                cross_align = "center",
                main_align = "space_around",
                children = [
                    render.Image(src = LANCER_BIKE),
                    render.Column(
                        cross_align = "start",
                        main_align = "center",
                        children = [
                            render.Text(content = "LANCER", font = "tb-8", color = "#00d4ff"),
                            render.Box(width = 1, height = 2),
                            time_widget,
                        ],
                    ),
                ],
            ),
        ],
    )

def render_highfive_scene(now, show_clock, time_format):
    sub = render_clock_badge(now, time_format) if show_clock else render.Text(content = "BAD GUYS", font = "tom-thumb", color = "#ffe144")
    return render.Box(
        color = BG_COLOR,
        width = 64,
        height = 32,
        child = render.Column(
            cross_align = "center",
            main_align = "center",
            children = [
                sub,
                render.Box(width = 1, height = 1),
                render.Image(src = HIGHFIVE),
            ],
        ),
    )

def render_kris_spotlight(now, show_clock, time_format):
    sub = render_clock_badge(now, time_format) if show_clock else render.Text(content = "HP 90/90", font = "tom-thumb", color = "#ffe144")
    return render.Box(
        color = BG_COLOR,
        width = 64,
        height = 32,
        child = render.Row(
            cross_align = "center",
            main_align = "space_evenly",
            children = [
                render.Image(src = KRIS_IDLE),
                render.Column(
                    cross_align = "start",
                    main_align = "center",
                    children = [
                        render.Row(
                            cross_align = "center",
                            children = [
                                render.Image(src = RED_HEART),
                                render.Box(width = 2, height = 1),
                                render.Text(content = "KRIS", font = "tb-8", color = "#00d4ff"),
                            ],
                        ),
                        render.Text(content = "LV 1 HUMAN", font = "tom-thumb", color = "#aaaaaa"),
                        sub,
                    ],
                ),
            ],
        ),
    )

def render_susie_spotlight(now, show_clock, time_format):
    sub = render_clock_badge(now, time_format) if show_clock else render.Text(content = "HP 110/110", font = "tom-thumb", color = "#ffe144")
    return render.Box(
        color = BG_COLOR,
        width = 64,
        height = 32,
        child = render.Row(
            cross_align = "center",
            main_align = "space_evenly",
            children = [
                render.Image(src = SUSIE_IDLE),
                render.Column(
                    cross_align = "start",
                    main_align = "center",
                    children = [
                        render.Text(content = "SUSIE", font = "tb-8", color = "#ff44aa"),
                        render.Text(content = "MONSTER", font = "tom-thumb", color = "#aaaaaa"),
                        sub,
                    ],
                ),
            ],
        ),
    )

def render_ralsei_spotlight(now, show_clock, time_format):
    sub = render_clock_badge(now, time_format) if show_clock else render.Text(content = "HP 70/70", font = "tom-thumb", color = "#ffe144")
    return render.Box(
        color = BG_COLOR,
        width = 64,
        height = 32,
        child = render.Row(
            cross_align = "center",
            main_align = "space_evenly",
            children = [
                render.Image(src = RALSEI_IDLE),
                render.Column(
                    cross_align = "start",
                    main_align = "center",
                    children = [
                        render.Text(content = "RALSEI", font = "tb-8", color = "#33ff88"),
                        render.Text(content = "PRINCE", font = "tom-thumb", color = "#aaaaaa"),
                        sub,
                    ],
                ),
            ],
        ),
    )

def render_lancer_spotlight(now, show_clock, time_format):
    sub = render_clock_badge(now, time_format) if show_clock else render.Text(content = "HP 80/80", font = "tom-thumb", color = "#ffe144")
    return render.Box(
        color = BG_COLOR,
        width = 64,
        height = 32,
        child = render.Row(
            cross_align = "center",
            main_align = "space_evenly",
            children = [
                render.Image(src = LANCER_DANCE),
                render.Column(
                    cross_align = "start",
                    main_align = "center",
                    children = [
                        render.Text(content = "LANCER", font = "tb-8", color = "#00d4ff"),
                        render.Text(content = "DARK JACK", font = "tom-thumb", color = "#aaaaaa"),
                        sub,
                    ],
                ),
            ],
        ),
    )

def main(config):
    tz = config.get("", "America/New_York")
    now = time.now().in_location(tz)

    mode = config.get("mode", "party")
    show_clock = config.bool("show_clock", False)
    time_format = config.get("time_format", "12h")

    if mode == "cycle":
        # Rotate scenes based on current time
        modes = ["party", "lancer_bike", "highfive", "kris", "susie", "ralsei", "lancer"]
        idx = int(now.minute) % len(modes)
        mode = modes[idx]

    if mode == "party":
        scene = render_party_scene(now, show_clock, time_format)
    elif mode == "lancer_bike":
        scene = render_lancer_joyride(now, show_clock, time_format)
    elif mode == "highfive":
        scene = render_highfive_scene(now, show_clock, time_format)
    elif mode == "kris":
        scene = render_kris_spotlight(now, show_clock, time_format)
    elif mode == "susie":
        scene = render_susie_spotlight(now, show_clock, time_format)
    elif mode == "ralsei":
        scene = render_ralsei_spotlight(now, show_clock, time_format)
    elif mode == "lancer":
        scene = render_lancer_spotlight(now, show_clock, time_format)
    else:
        scene = render_party_scene(now, show_clock, time_format)

    return render.Root(
        delay = 140,
        child = scene,
    )

def get_schema():
    return schema.Schema(
        version = "1",
        fields = [
            schema.Dropdown(
                id = "mode",
                name = "Display Mode",
                desc = "Choose what scene to display",
                icon = "gamepad",
                default = "party",
                options = [
                    schema.Option(display = "Party Walk (All 4 Characters)", value = "party"),
                    schema.Option(display = "Lancer Joyride (Bike)", value = "lancer_bike"),
                    schema.Option(display = "Susie & Lancer High Five", value = "highfive"),
                    schema.Option(display = "Kris Spotlight", value = "kris"),
                    schema.Option(display = "Susie Spotlight", value = "susie"),
                    schema.Option(display = "Ralsei Spotlight", value = "ralsei"),
                    schema.Option(display = "Lancer Spotlight", value = "lancer"),
                    schema.Option(display = "Cycle All Scenes", value = "cycle"),
                ],
            ),
            schema.Toggle(
                id = "show_clock",
                name = "Show Clock",
                desc = "Display current time on screen",
                icon = "clock",
                default = False,
            ),
            schema.Dropdown(
                id = "time_format",
                name = "Time Format",
                desc = "12h or 24h clock",
                icon = "clock",
                default = "12h",
                options = [
                    schema.Option(display = "12-hour (3:04 PM)", value = "12h"),
                    schema.Option(display = "24-hour (15:04)", value = "24h"),
                ],
            ),
        ],
    )
