load("encoding/base64.star", "base64")
load("render.star", "render")
load("schema.star", "schema")
load("time.star", "time")

PARTY_WALK_B64 = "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"
LANCER_BIKE_B64 = "R0lGODlhQAAgAIMAABIMIsjIyADU/1WFvf///zIyMgAAAHOChQBKeaORplVVW//DAKCLlAAAAAAAAAAAACH/C05FVFNDQVBFMi4wAwEAAAAh+QQADQAAACwAAAAAQAAgAAAI/wABCBxIsKDBgwgTKlzIsKHDhxAjSpxIsaLFixgzatzIsaPHjyAfChgooCSAkiNRnjSpMuTBkQJTnpwJc2ZMmxERDBgwsaZKmT5hmsy508AABBJ90lx682bNhjoNSD2alOXSlCytPmU4QOpUni4rRvVqFGnYiQgIGCigtgDVsxLTEhhAQC2BAg4DBBCod29fAH4P+tULmHBgg3brGqibF7DjwIMRQnbMd2/BxTrVFmXMELJhy5YFFz5MeWDmuncLrC3A1qzCybBDD4RdmrDpnQjW7mTNmnNCBrZpk64ce7LABAcAJEiwczdvsHAbJudNXTX06AyXr0ZNIAHCBdgLKkwYr2B5ArmuwydMDkABgAPedeJmD2ABeAbqBbpP4D45/OTe+XeAffkN5J5y7wl0QH8HNNidfeAVSJ94+ik4YIQFvtdfQQ1m6OGH+QUEACH5BAENAA0ALBYAEwAGAAoAgxIMIsjIyADU/1WFvf///zIyMgAAAHOChQBKef/DAKORplVVW6CLlAAAAAAAAAAAAAgZABsIFMhgoMGDCAcWTJgggcGGBx0OlDgwIAAh+QQBDQANACwWABUABgAFAIMSDCLIyMgA1P9Vhb3///8yMjIAAABzgoUASnn/wwCjkaZVVVugi5QAAAAAAAAAAAAIFAAbCGzAgMFAgQYPNkjAUCHCBgEBACH5BAENAA0ALBsAFwACAAIAgxIMIsjIyADU/1WFvf///zIyMgAAAHOChQBKef/DAKORplVVW6CLlAAAAAAAAAAAAAgGABkIZBAQACH5BAENAA0ALBgAFgAFAAIAgxIMIsjIyADU/1WFvf///zIyMgAAAHOChQBKef/DAKORpqCLlFVVWwAAAAAAAAAAAAgLABsIbLBgwcAGAQEAIfkEAQ0ADQAsGQAVAAIAAgCDEgwiyMjIANT/VYW9////MjIyAAAAc4KFAEp5/8MAoIuUo5GmVVVbAAAAAAAAAAAACAcAFTRQoCAgADs="
HIGHFIVE_B64 = "R0lGODlhQAAgAIMAABIMIgAAAP/hRAAgF1WFvYgXav////iD1zIyMvqxOv/9AJ8Yz1RHjwAAAAAAAAAAACH/C05FVFNDQVBFMi4wAwEAAAAh+QQADwAAACwAAAAAQAAgAAAI/wABCBxIsKDBgwgTKlzIsKHDhxAjSpwYUYAAgRYvWjSYEYBGjyA7gqSY8KPJkQMvYgzJMiXJkio7fiR4UuNGkSpfcmR5kibPlS51wlxpk+PNjSNxCl3KtKnTp1CjSp2qc0CAAlgDUD0YQCtCBQoEdsVKtsCArQUDECBwECyAsADIHjhg9ixasWvVFgQbFm6BAAcG0MVqd6taAl31JsQ6d8FgwmjXIk7sFUBXy17nai5rlurhvIkHqgXslXSABVYJF4762YCBAK7Fjj6QwPGBxAOsBlgt9fBr17+BTwY8d3duq1bvqnUNGzhz2advH++qeSsB5wiyI7ic8Hju2wl4O25tboCAdgTmF+ZGnRvwgspP855Hv1a9caua4TuVHOC8eQSvITQAWQOwN1durCU2H4DlsSUQAwwIxFldxxn2GncNVpZAAgDkRuCA3nEo1XXPDYRYQeF5V5CKrK0VIEMpiicQgglGlKKAIt6lo0ABAQAh+QQBDwANACwdAAwABgADAIMSDCIAAAD/4UQAIBdVhb2IF2r////4g9cyMjL//QD6sTqfGM9UR48AAAAAAAAAAAAIDQAbNEiQQKBBgwURBgQAIfkEAQ8ADQAsHAANAAcAAgCDEgwiAAAA/+FEACAXVYW9iBdq////+IPXMjIy//0A+rE6nxjPVEePAAAAAAAAAAAACAwAGyRoQFDgwIIEAwIAIfkEAQ8ADgAsEAAMACEAEwCDEgwiAAAA/+FEACAXVYW9iBdq////MjIy+IPX//0AnxjP+rE6VEePXx+cAAAAAAAACLsAHQgcSLCgQYEBEh5cyLChQwcBHkYUWGAARYkSCxQgaBEjw4gBGixQMMBix4cfJxo8ifIgAgcvHWi8eJAASJUEEyo0oECBA4sVPwo0oJDhSIEsBwY4gJAoTqcCEcQcWBJkTp03AxggalCnQQRFCW7NiZJlQotbDRBomXOAT5wFmRIkYLMhgwEBSDroCdEB3YU3H7rl+zPngcM7/RJkQBOozK4HI65lGBQi3KEODBS8vICtgwNhHXZ2OCAgACH5BAEPAA0ALBAADAAhABMAgxIMIgAAAP/hRAAgF1WFvYgXav////iD1zIyMv/9APqxOp8Yz1RHjwAAAAAAAAAAAAi2ABsIHEiwoEGBBRIeXMiwocMGBB4SPHBA4ICHER0WCFBxYAGJGRd+pLjggMKPEht2NIgy5cEADWA2GCDz4kEDBhrgPKigZMUAAS7CtLkwZ8ydDAfYlGlQpoEASAUyjbmgINCKKyHi3ImgK1CXMRUQHUgAAUGzD6sOPLAAJgECAdCCpXlxrNWCXY2KTDig6oCKQqcSzPn2YQGldgU+/Sow4lQFFhHOnFwwZNOGiQ06BitRMGeeAQEAOw=="
KRIS_SCENE_B64 = "R0lGODlhQAAgAIMAABELI6qqqv/hRADU//8AAPKhoUgBLnX77Wp7xOsAlf/X18fj8oMVWv9kZAAAAAAAACH/C05FVFNDQVBFMi4wAwEAAAAh+QQADQAAACwAAAAAQAAgAAAI/wABCBxIsKDBgwgTKlzIsKHDhxAjSpxIsaLFiwYJEACgEaPHhAQaaBw5cAAAkwNSnlSZ0uRHhiNjlnSJUiDNlw9jbiw5k+dKlzgXkiSo8qTRozaDNtxJ1GjNlj+VSp1KtarVqwEGZs1akCvBrQDAig2wlaxHr2C/etUatm1ZsW7Psl0rkG5Ys3DfxoVoQIECA1/nGrSbN27hhAgMFvALWKvZtl0fCyZbGO7BA5gPEDSw+O9Vh5kBaBbYt4Dpzw8TGFRgujFqhgliEzRdwDVBAQBwC9hdcLdu3gJ/C3eIIEFiAAYY0E6oO7fz286bB49OHXZsBJqTc1boOzfwgd2l4zf23ny8wwUAFixIzoB79YPln4N/D1E9cvfSe/MOD37/99cABkgRegAgQKCAxB13HIIMNuggAAEBACH5BAENAA4ALAYAEAAPAA4AgxELI6qqqv/hRADU//8AAEgBLv/X12p7xHX77esAlfKhocfj8oMVWv9kZAAAAAAAAAhVAB0IHEhQYAEHBhAQPFDwIEKBAAoONCCQYkSICgUqoOjA4QGGBAtQVFDwQIIFBjkOTCDwwIKIIjtKjIgAQAEGMiUOvJhTJ0SDPoMKFcqQp06jIHUGBAAh+QQBDQAOACwFABEABwAHAIMRCyOqqqr/4UQA1P//AABIAS7/19dqe8R1++3rAJXyoaHH4/KDFVr/ZGQAAAAAAAAIGwAdCBwIYOCBgQgTOkhgkOEBhgIBAEhQMGLCgAAh+QQBDQAOACwFABAAEAAOAIMRCyOqqqr/4UQA1P//AABIAS7yoaFqe8R1++3/19frAJXH4/KDFVr/ZGQAAAAAAAAIVwAdCBxIkGCBAg4ADFRYsGHCAxALGnDoAAECgwMnCjxg8WJDhAAiJmToYKIBhAMVOFCgEKFJhyxDMnBJEQACkigdQlzgYEEBBhSDCh0qkCRJijwTJnUYEAAh+QQBDQAOACwFABIABwAGAIMRCyOqqqr/4UQA1P//AABIAS7yoaFqe8R1++3rAJX/19fH4/KDFVr/ZGQAAAAAAAAIGQAdIHDgAEBBgggTKjyY4ADBBAkWHnCIMCAAIfkEAQ0ADgAsBQASAAcABgCDEQsjqqqq/+FEANT//wAASAEu8qGhdfvtanvE6wCV/9fXx+PygxVa/2RkAAAAAAAACBkAHQgceGCgwYMGAThIIBAAgoMAEjB86CAgADs="
SUSIE_SCENE_B64 = "R0lGODlhQAAgAIMAABIMIgAgF6qqqv9Eqv/hRIgXagAAAJCVu/iD1z7pwp8Yz3VWoV8fnPqxOlRPSAAAACH/C05FVFNDQVBFMi4wAwEAAAAh+QQADQAAACwAAAAAQAAgAAAI/wABCBxIsKDBgwgTKlzIsKHDhxAjSpxIsaLFixgzahzAEcAAjx47cvw4UuPEjwJJghyIEqVJiSVVllzZ8eVJkC5bprQJU6RPkj95CixAlGgAoRqLKi0Q4CjSikuZMn1aMUABBkqtFgBgYKAAAF8FiAU7VmzYsmi/NjTAtutArU3jWl2wwGtZsHjDElSrNu9CAwkCB3Y7tGgABIgDLCDsV6/jsXjJCoSMELDgAwsOuNVq+LACBAoKOm7sdbJp030LCk5woHVrtguaMrUaQEFTBrb35r17lu9k3goNZHaNeTGA2XFxJ6aq0LUD428RNLWdm3lw4dAFHgZdu6l1hmwNym6Vi5AAAPME0hs0L5B9evYWxyto4P0g+vP4Cao/7z7/RPmJxVWeeu+tN1B/8E1kW1OISXcVA04VdF+C+h3Ynn8UdReXURDahx+F7REoIogZctbhdxKNVx+KEam4IosOBdDAjADISB+MOOaoo0ABAQAh+QQBDQAPACwQAAsACwAIAIMSDCIAIBeqqqr/RKr/4USIF2oAAACQlbv4g9c+6cKfGM91VqFfH5z6sTpUT0gAAAAIGQAfMHhAsKDBgwYDIFzIsKHDgwUELozYMCAAIfkEAQ0ADwAsDwALAAsACACDEgwiACAXqqqq/0Sq/+FEiBdqAAAAkJW7+IPXPunCnxjPdVahXx+c+rE6VE9IAAAACB0AHwgcSLAAwYMHAyBUOJABwocEGUI06BCiRIQBAQAh+QQBDQAPACwPAA0ACwAFAIMSDCIAIBeqqqr/RKr/4USIF2oAAACQlbv4g9c+6cKfGM91VqFfH5z6sTpUT0gAAAAIFwAfCBw4kAGDBwUIKlyoMCFDggEQLgwIACH5BAENAA8ALA8ACwALAAcAgxIMIgAgF6qqqv9Eqv/hRIgXagAAAPiD15CVuz7pwp8Yz3VWoV8fnPqxOlRPSAAAAAgeAB88KCCwoMAABhMmZJCwAEGEDyAqnEjxgEGJEwMCACH5BAENAA8ALBAACwAEAAgAgxIMIgAgF6qqqv9Eqv/hRIgXagAAAPiD15CVuz7pwp8Yz3VWoV8fnPqxOlRPSAAAAAgRAB8weECwoMGDCAkWELiQYEAAOw=="
RALSEI_SCENE_B64 = "R0lGODlhQAAgAIMAABIMIgAAAP/hRDP/iKqqqjhwXk3MjvYOl////wAAAAAAAAAAAAAAAAAAAAAAAAAAACH/C05FVFNDQVBFMi4wAwEAAAAh+QQADQAAACwAAAAAQAAgAAAI/wABCBxIsKDBgwgTKlzIsKHDhxAjSpxIsaLFixgzVhzAEQDHAR4HfvTYcaRGhyBThgQpkGVIkScfdiSpsmVJly5jLlTJs2DNljob9kx5k6jRoEhjGjBQYCnTAEkvBnC6NECAAlEpTqVawOpVhATCAghLYKxYsmbLorXote1UrAfVjp1LV25ZgXcxdrVqwKsBsGfz3rU7UCxGtwj4gi1cF+9cwRn38u1rFW5ByGrPPg6ct6JXyVctZ3UY4ECBrgUOqF4NdTTE1V1Xr3YtsfVpq6ZbGxQAgLeA3wV/+wYucLjxiKGdig7euznv3c4HPo8+vWHopnx1BwcuHHr05sXDVzlXeL0pVe0EfYP3rr76c/WkT5tXjrB9/eLc0+Mfz7Ay0660VQQgAF8FOJFVAlVmYESnLejggxA6FBAAIfkEAQ0ACQAsBgAPAAsADACDEgwiAAAA/+FEM/+IqqqqOHBeTcyO9g6X////AAAAAAAAAAAAAAAAAAAAAAAAAAAACCgAEwgMILCgwQIGEypcyDABQYIKDzQceCAAxIkLL2IUiHCjQgMFDQQEACH5BAENAAkALAYADwALAAwAgxIMIgAAAP/hRDP/iKqqqjhwXk3MjvYOl////wAAAAAAAAAAAAAAAAAAAAAAAAAAAAgiABMILCCwoMGDCBMqVEgQYYCFAg8ofAgRYkOHFSEaSFAgIAAh+QQBDQAJACwGAAsADAASAIMSDCIAAAD/4UQz/4iqqqo4cF5NzI72Dpf///8AAAAAAAAAAAAAAAAAAAAAAAAAAAAIVwATCAyQoIABgQkIIiyAsODABAcXBmDYsKLFhwMNGEBw8aBGhwkrKqRIMWTFAwEUWjwgkCHLhilVhnxZkeFBhjIpGiAY8SJEnz0xLnSY0uJEkDUdMmQYEAAh+QQBDQAJACwGABAACQAJAIMSDCIAAAD/4UQz/4iqqqo4cF5NzI72Dpf///8AAAAAAAAAAAAAAAAAAAAAAAAAAAAIHQATFEhAsKDBgwkCBECY4IBAhAsZMhwosWLFAgEBADs="
LANCER_SCENE_B64 = "R0lGODlhQAAgAIIAABIMIqqqqv/hRAAAAADU/1WFvf///zIyMiH/C05FVFNDQVBFMi4wAwEAAAAh+QQADQAAACwAAAAAQAAgAAAI/wABCBxIsKDBgwgTKlzIsKHDhxAjSpxIsaLFixgzXiQwkIBHAB45hgT5caRGhxwFigTJMiVLlS9PMnQ5ciXNlB9lNqTZsidMmC51JqzZU2TJkjGFKl3KtKlThwMKDBBYoOqAqAUSBgggcCtXrwC+Hvy6NWxZsQaxSo16tW1WhGLjhjULdy5augfVXj3Q9urbsXbPcp1bF+xgwgerFjBgYEDjvlIL251ctqDcu5UNKmbM2PHjyGMHX55M0HBguZqrdr7a2QDfpw6rChxwgK9Uxgdgx15b2yrt17oZqqatuHbnhAIAJBfAvCDz5c0FQp++MGrj3gVqH2CMXLn35ASXf0MfKL78Q+3a2SJv/tw5e+/w24t/SBu3eoTmDZqfP55/Q9aPXdWdf+Sx9550BoJHH3fBVXRfgxNhBSFFfU1o4YUYChQQACH5BAENAAgALAYADQAOAAwAghIMIqqqqv/hRAAAAADU/1WFvf///zIyMghZABEAGIhAIIABCAogQHhwAMMBBSImZFgwIQCJFQseTKjwQEaNAw8WQLiQJMiNBgxkhGiwoAGHCFKSHBBy4wGWKT0u/MgzYUaFFVUWdAjTZ0ahFQd4hAkUQUAAIfkEAQ0ACAAsBwAOAAQAAwCCEgwiqqqq/+FEAAAAANT/VYW9////MjIyCA0AERQQOACBQQAFEQQEACH5BAENAAgALAYADgAFAAYAghIMIqqqqv/hRAAAAADU/1WFvf///zIyMggYABEAGAhAIMEBBQoIRJgQAQKGDh0OQBAQACH5BAEaAAgALAcADwAEAAQAghIMIqqqqv/hRAAAAADU/1WFvf///zIyMggQAAcMKICgIIIBBg0AAFAwIAA7"
SAVE_STAR_B64 = "R0lGODlhBwAHAIEAAAAAAP/XAP//3P///yH/C05FVFNDQVBFMi4wAwEAAAAh+QQJDwAAACwAAAAABwAHAAAIHQABCAwgsCAAggYBCCgYIICAAQIaFlyYEKFBiwEBACH5BAkPAAAALAAAAAAHAAcAgQAAAP//3P/XAAAAAAgaAAEIHChQwECDAgMAUEiQ4UCFDhECkEgQQEAAIfkECQ8AAAAsAAAAAAcABwCBAAAA/9cA///cAAAACBkAAQgcSDAAQQABBBgUmFCAwoEJF0I8eDAgACH5BAkPAAAALAAAAAAHAAcAgQAAAP/XAOuMFP///wgeAAEIFCCwIIAABg8GQAhAwMIBCwkqZFiQYkGJAAICADs="

# Decoded scene animations
PARTY_WALK = base64.decode(PARTY_WALK_B64)
LANCER_BIKE = base64.decode(LANCER_BIKE_B64)
HIGHFIVE = base64.decode(HIGHFIVE_B64)
KRIS_SCENE = base64.decode(KRIS_SCENE_B64)
SUSIE_SCENE = base64.decode(SUSIE_SCENE_B64)
RALSEI_SCENE = base64.decode(RALSEI_SCENE_B64)
LANCER_SCENE = base64.decode(LANCER_SCENE_B64)
SAVE_STAR = base64.decode(SAVE_STAR_B64)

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

def main(config):
    tz = config.get("", "America/New_York")
    now = time.now().in_location(tz)

    mode = config.get("mode", "party")
    show_clock = config.bool("show_clock", False)
    time_format = config.get("time_format", "12h")

    if mode == "cycle":
        modes = ["party", "lancer_bike", "highfive", "kris", "susie", "ralsei", "lancer"]
        idx = int(now.minute) % len(modes)
        mode = modes[idx]

    if mode == "party":
        scene_img = PARTY_WALK
    elif mode == "lancer_bike":
        scene_img = LANCER_BIKE
    elif mode == "highfive":
        scene_img = HIGHFIVE
    elif mode == "kris":
        scene_img = KRIS_SCENE
    elif mode == "susie":
        scene_img = SUSIE_SCENE
    elif mode == "ralsei":
        scene_img = RALSEI_SCENE
    elif mode == "lancer":
        scene_img = LANCER_SCENE
    else:
        scene_img = PARTY_WALK

    if show_clock:
        root_child = render.Stack(
            children = [
                render.Image(src = scene_img),
                render.Padding(
                    pad = (2, 1, 0, 0),
                    child = render_clock_badge(now, time_format),
                ),
            ],
        )
    else:
        root_child = render.Image(src = scene_img)

    return render.Root(
        delay = 140,
        child = root_child,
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
