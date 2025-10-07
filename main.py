from collections import OrderedDict
from configparser import ConfigParser
from json import dump, load
from os import path
from pathlib import Path
from random import sample, shuffle
from sys import platform
from tkinter import BOTH, messagebox

from customtkinter import (
    END,
    CTk,
    CTkButton,
    CTkEntry,
    CTkFrame,
    CTkImage,
    CTkInputDialog,
    CTkLabel,
    CTkRadioButton,
    CTkSegmentedButton,
    IntVar,
    StringVar,
    set_appearance_mode,
)
from PIL import Image

MAPPING_PRECISION = 3


def get_country_mappings():
    with open(MAPPINGS_PATH) as f:
        return OrderedDict([mapping for mapping in load(f).items()])


def write_country_mappings(data):
    with open(MAPPINGS_PATH, "w") as f:
        return dump(data, f, indent=3)


def sort_continent_mappings(mappings):
    return OrderedDict(
        sorted(mappings.items(), key=lambda mapping: mapping[1]["identifier"])
    )


def get_continent(country):
    alpha2 = pc.country_name_to_country_alpha2(country)
    continent_code = pc.country_alpha2_to_continent_code(alpha2)
    continent = pc.convert_continent_code_to_continent_name(continent_code)
    return continent


def on_click(e):
    dialog = CTkInputDialog(
        text="Enter a country: ", title="Map Country Coordinates"
    )
    country = dialog.get_input()
    try:
        parts = country.split("!")
        if len(parts) == 1 or (len(parts) > 1 and not parts[1]):
            continent = get_continent(parts[0])
        else:
            continent = parts[1]
            country = parts[0]
    except Exception as ex:
        return messagebox.showerror(message=f"{type(ex).__name__}: {ex}")

    relx = round(e.x / root.winfo_screenwidth(), MAPPING_PRECISION)
    rely = round(e.y / root.winfo_screenheight(), MAPPING_PRECISION)

    append_country_mapping(
        get_country_mappings(),
        relx,
        rely,
        continent.casefold(),
        country.casefold(),
    )


def append_country_mapping(mappings, relx, rely, continent, country):
    if continent not in mappings:
        mappings[continent] = {}
    continent_mappings = sort_continent_mappings(mappings[continent])

    if country in continent_mappings:
        return messagebox.showerror(message="Country already in mappings")

    if len(continent_mappings) != 0:
        last_identifier = int(
            continent_mappings.copy().popitem(last=True)[1]["identifier"]
        )
    else:
        last_identifier = 0

    mappings[continent][country] = {
        "identifier": last_identifier + 1,
        "relCoords": [relx, rely],
    }
    write_country_mappings(mappings)


def on_selector_click(event, button, country):
    global selected_country
    selected_country = country


def get_available_countries(continent):
    with open(MAPPINGS_PATH) as f:
        try:
            return [mapping[0] for mapping in load(f)[continent].items()]
        except KeyError:
            return []


def get_quiz_mode():
    return quiz_mode.get()[:-6]


def using_click_mode():
    return get_quiz_mode() == QUIZ_MODES[0]


def update_timer():
    global seconds
    seconds += 1
    timer.configure(text=f"Timer: {seconds}s")
    if not stop_timer:
        root.after(1000, update_timer)


def finished_quiz():
    global stop_timer

    if (using_click_mode() and not countries) or (
        not using_click_mode() and not pointer_map
    ):  # all done
        stop_timer = True
        messagebox.showinfo(
            "Geo Quiz",
            f"You finished the quiz, congratulations!\n\nYou got {correct} country(s) correct.\nYou got {wrong} country(s) wrong.\nYou skipped {skipped} country(s).",
        )
        back_to_menu()
        return True
    return False


def next_country():
    global current_country, selected_country, current_pointer_data
    selected_country = None

    if finished_quiz():
        return

    if using_click_mode():
        current_country = countries[0]
        prompt_label.configure(text=f"Click on {current_country.title()}")
        del countries[0]
    else:
        if "current_pointer_data" in globals().keys():
            current_pointer_data[0].place_forget()

        current_pointer_data = pointer_map.popitem(last=False)
        current_country = current_pointer_data[1][0]
        current_pointer_data[0].place(
            relx=current_pointer_data[1][1],
            rely=current_pointer_data[1][2],
            anchor="c",
        )


def update_submit_label_dim(label):
    root.update()
    label.configure(
        width=label.winfo_reqwidth() * 1.075,
        height=label.winfo_reqheight() * 1.075,
    )


def on_submit():
    global correct, wrong, selected_country

    if (using_click_mode() and not selected_country) or (
        not using_click_mode() and not country_entry.get()
    ):
        messagebox.showerror(
            "Error", "You have not selected/entered a country!"
        )
        return root.focus_force()

    submit_status_label = CTkLabel(quiz_container, text="", text_color="white")
    selected_country = (
        selected_country
        if using_click_mode()
        else country_entry.get().strip().casefold()
    )
    if (using_click_mode() and selected_country == current_country) or (
        selected_country == current_country
    ):
        correct += 1
        submit_status_label.configure(
            text="Correct!",
            bg_color=COLOUR_SCHEME["RIGHT"],
            font=("Arial", 40),
        )
    else:
        wrong += 1
        submit_status_label.configure(
            text=f"Wrong!{' You clicked' if using_click_mode() else ''}{' ' + selected_country.title(
            ) if using_click_mode() else ' The country was ' + current_country.title()}",
            bg_color=COLOUR_SCHEME["WRONG"],
            font=("Arial", 40),
        )

    update_submit_label_dim(submit_status_label)
    submit_status_label.place(relx=0.5, rely=0.1, anchor="c")
    if using_click_mode():
        selected_button.set(-1)
    else:
        country_entry.delete(0, END)

    submit_button.configure(state="disabled")
    skip_button.configure(state="disabled")
    root.after(1000, lambda: submit_status_label.place_forget())
    root.after(1000, lambda: submit_button.configure(state="normal"))
    root.after(1000, lambda: skip_button.configure(state="normal"))
    next_country()


def back_to_menu():
    quiz_container.pack_forget()
    make_main_content()


def skip_country():
    global skipped
    skipped += 1
    if using_click_mode():
        selected_button.set(-1)
    else:
        country_entry.delete(0, END)
        submit_status_label = CTkLabel(
            quiz_container,
            text_color="white",
            text=f"Wrong! The country was {current_country.title()}",
            bg_color=COLOUR_SCHEME["WRONG"],
            font=("Arial", 40),
        )
        update_submit_label_dim(submit_status_label)
        submit_status_label.place(relx=0.5, rely=0.1, anchor="c")
        root.after(1000, lambda: submit_status_label.place_forget())
    next_country()


def tab_to_radiobutton(mode):
    global selected_country

    current_country_num = selected_button.get()
    offset = 1 if mode == "+" else -1
    new_country_num = current_country_num + offset

    if new_country_num > total_countries - 1:
        new_country_num = 0
    elif new_country_num < 0:
        new_country_num = total_countries - 1

    selectors[new_country_num].invoke()
    selected_country = selector_countries[new_country_num]


def handle_game_keybind(kb, *, mode=None):
    if on_game:
        if kb == "back":
            back_button.invoke()
        elif kb == "submit":
            submit_button.invoke()
        elif kb == "skip":
            skip_button.invoke()
        elif kb == "tab":
            tab_to_radiobutton(mode)


def make_quiz_content(continent):
    global \
        first_session_init, \
        seconds, \
        timer, \
        submit_button, \
        submit_status_label, \
        prompt_label, \
        quiz_container, \
        selected_button, \
        on_game, \
        on_home_menu, \
        back_button, \
        skip_button, \
        selectors, \
        selector_countries, \
        pointer_map, \
        country_entry
    root.attributes("-fullscreen", True)
    on_game = True
    on_home_menu = False

    quiz_container = CTkFrame(root)

    light_image = Image.open(path.join(ASSETS_PATH, continent + "_light.jpg"))
    dark_image = Image.open(path.join(ASSETS_PATH, continent + "_dark.png"))
    country_img = CTkLabel(
        quiz_container,
        text="",
        image=CTkImage(
            light_image=light_image,
            dark_image=dark_image,
            size=(root.winfo_screenwidth(), root.winfo_screenheight()),
        ),
    )
    country_img.place(relx=0.5, rely=0.5, anchor="c")
    quiz_container.pack(expand=True, fill=BOTH)

    if MAPPING_DEV_MODE:
        country_img.bind("<Button-1>", lambda e: on_click(e))

    submit_button = CTkButton(
        quiz_container,
        text="Submit [ ENTER ]",
        font=("Arial", 16),
        command=on_submit,
        fg_color=COLOUR_SCHEME["BUTTON"],
        hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
    )
    submit_button.place(relx=0.45, rely=0.925, anchor="c")
    root.bind("<Return>", lambda e: handle_game_keybind("submit"))

    skip_button = CTkButton(
        quiz_container,
        text="Skip [ ESCAPE ]",
        font=("Arial", 16),
        command=skip_country,
        fg_color=COLOUR_SCHEME["BUTTON"],
        hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
    )
    skip_button.place(relx=0.55, rely=0.925, anchor="c")
    root.bind("<Escape>", lambda e: handle_game_keybind("skip"))

    back_button = CTkButton(
        quiz_container,
        text="Back [ SHIFT + ESC ]",
        font=("Arial", 16),
        command=back_to_menu,
        fg_color=COLOUR_SCHEME["BUTTON"],
        hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
    )
    back_button.place(relx=0.07, rely=0.04, anchor="c")
    root.bind("<Shift-Escape>", lambda e: handle_game_keybind("back"))

    seconds = 0
    timer = CTkButton(
        quiz_container,
        text="Timer: 0s",
        text_color="white",
        font=("Arial", 16),
        state="disabled",
        text_color_disabled=back_button._text_color,
        fg_color=COLOUR_SCHEME["BUTTON"],
        hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
    )
    timer.place(relx=0.07, rely=0.085, anchor="c")
    if first_session_init:
        root.after(1000, update_timer)
        first_session_init = False

    if get_quiz_mode() == QUIZ_MODES[0]:
        selectors, selector_countries, selected_button, prompt_label = (
            make_clickmode_widgets(continent)
        )
    else:
        pointer_map, country_entry = make_typedmode_widgets(continent)


def make_typedmode_widgets(continent):
    pointers = []
    pointer_data = []
    data = sort_continent_mappings(get_country_mappings()[continent])
    for entry in data.items():
        country = entry[0]
        pointer = CTkLabel(
            quiz_container,
            text="",
            width=25,
            height=25,
            bg_color=COLOUR_SCHEME["POINTER"],
        )
        pointers.append(pointer)
        coords = entry[1]["relCoords"]
        pointer_data.append((country, coords[0], coords[1]))

    country_entry = CTkEntry(
        quiz_container,
        placeholder_text="Enter country [ 1 ]",
        font=("Arial", 30),
        justify="center",
    )
    root.update()
    country_entry.configure(height=country_entry.winfo_reqheight() * 1.1)
    country_entry.place(relx=0.5, rely=0.97, anchor="c", relwidth=0.2)

    zipped_pointer_data = dict(zip(pointers, pointer_data))
    return (
        OrderedDict(
            sample(list(zipped_pointer_data.items()), len(zipped_pointer_data))
        ),
        country_entry,
    )


def make_clickmode_widgets(continent):
    selectors = []
    selector_countries = []
    data = sort_continent_mappings(get_country_mappings()[continent])
    selected_button = IntVar()
    for entry in data.items():
        country = entry[0]
        button_container = CTkFrame(quiz_container, width=25, height=25)
        button = CTkRadioButton(
            button_container,
            text="",
            variable=selected_button,
            value=entry[1]["identifier"] - 1,
            width=20,
            height=20,
            radiobutton_height=20,
            radiobutton_width=20,
            corner_radius=0,
            fg_color=COLOUR_SCHEME["BUTTON"],
            hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
        )
        button.place(relx=0.619, rely=0.499, anchor="c")
        coords = entry[1]["relCoords"]
        button.bind(
            "<Button-1>",
            lambda e, b=button, c=country: on_selector_click(e, b, c),
        )
        button_container.place(relx=coords[0], rely=coords[1], anchor="c")

        selectors.append(button)
        selector_countries.append(country)

    selected_button.set(-1)

    root.bind("<Tab>", lambda e: handle_game_keybind("tab", mode="+"))
    keybind = (
        "<Shift-KeyPress-Tab>"
        if platform.casefold() != "linux"
        else "<Control-ISO_Left_Tab>"
    )
    root.bind(keybind, lambda e: handle_game_keybind("tab", mode="-"))

    prompt_label = CTkLabel(
        quiz_container, text="Click on...", font=("Arial", 40)
    )
    prompt_label.place(relx=0.5, rely=0.97, anchor="c")

    if cfg.get("program", "first_time_click_quiz") == "1":
        messagebox.showinfo(
            "Click Mode",
            "Use [ TAB ] and [ SHIFT+TAB ] to move between country selectors.",
        )
        root.focus_force()
        update_config("program", "first_time_click_quiz", "0")

    return selectors, selector_countries, selected_button, prompt_label


def init_quiz(continent):
    global \
        countries, \
        selected_country, \
        correct, \
        wrong, \
        skipped, \
        total_countries, \
        stop_timer

    stop_timer = False
    selected_country = None
    correct = 0
    wrong = 0
    skipped = 0

    countries = get_available_countries(continent)
    if not countries and not MAPPING_DEV_MODE:
        messagebox.showerror(
            "Error",
            f"No data available for {
                continent}, please wait for a new version of Geo Game.",
        )
        return root.focus_force()

    total_countries = len(countries)
    container.pack_forget()

    shuffle(countries)
    make_quiz_content(continent)
    if not MAPPING_DEV_MODE:
        next_country()


def change_setting(mode, setting_name, nickname, strvar, keybind_map):
    if mode == cfg.get("program", setting_name):
        messagebox.showerror(
            "Error", f"You have already selected this {nickname} mode!"
        )
        root.focus_force()
        return False

    strvar.set(f"{mode} {keybind_map[mode]}")
    update_config("program", setting_name, mode)
    return True


def change_appearance_mode(mode):
    change_setting(
        mode, "appearance", "appearance", ap_mode, AP_MODE_KEYBIND_MAP
    )
    set_appearance_mode(mode)


def change_quiz_mode(mode):
    change_setting(
        mode, "quiz_mode", "quiz mode", quiz_mode, QUIZ_MODE_KEYBIND_MAP
    )


def change_cb_mode(mode):
    if change_setting(
        mode, "cb_mode", "colourblind mode", cb_mode, CB_MODE_KEYBIND_MAP
    ):
        container.pack_forget()
        make_main_content()


def handle_keypress_keybind(e):
    if on_home_menu:
        if e.char == "1":
            goto_eu.invoke()
        elif e.char == "2":
            goto_af.invoke()
        elif e.char == "3":
            goto_sa.invoke()
        elif e.char == "4":
            goto_as.invoke()
        elif e.char == "5":
            goto_oc.invoke()
        elif e.char in AP_MODE_MAP.keys():
            change_appearance_mode(AP_MODE_MAP[e.char])
        elif e.char in QUIZ_MODE_MAP.keys():
            change_quiz_mode(QUIZ_MODE_MAP[e.char])
        elif e.char in CB_MODE_MAP.keys():
            change_cb_mode(CB_MODE_MAP[e.char])

    elif e.char == "1" and on_game:
        country_entry.focus_set()


def update_config(sec, opt, val):
    cfg[sec][opt] = val

    with open(CFG_PATH, "w") as f:
        cfg.write(f)


def make_main_content():
    global \
        container, \
        on_game, \
        on_home_menu, \
        goto_eu, \
        goto_af, \
        goto_sa, \
        goto_as, \
        goto_oc, \
        quiz_mode, \
        ap_mode, \
        cb_mode, \
        COLOUR_SCHEME
    COLOUR_SCHEME = COLOURS[cfg.get("program", "cb_mode")]
    root.attributes("-fullscreen", False)
    on_game = False
    on_home_menu = True
    container = CTkFrame(root)
    container.pack(expand=True, fill=BOTH)

    title_label = CTkLabel(container, text="Geo Game", font=("Arial", 50))
    title_label.place(relx=0.5, rely=0.2, anchor="c")

    quiz_mode = StringVar()
    quiz_mode_seg_button = CTkSegmentedButton(
        container,
        values=[
            mode + " " + QUIZ_MODE_KEYBIND_MAP[mode] for mode in QUIZ_MODES
        ],
        variable=quiz_mode,
        command=lambda sel: change_quiz_mode(sel[:-6]),
        selected_color=COLOUR_SCHEME["BUTTON"],
        selected_hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
        unselected_hover_color=COLOUR_SCHEME["UNSEL_BUTTON_HOVER"],
    )
    quiz_mode_seg_button.place(relx=0.5, rely=0.325, anchor="c")
    cfg_quiz_mode = cfg.get("program", "quiz_mode")
    quiz_mode.set(f"{cfg_quiz_mode} {QUIZ_MODE_KEYBIND_MAP[cfg_quiz_mode]}")

    goto_container = CTkFrame(
        container,
        border_color=quiz_mode_seg_button._sb_fg_color,
        border_width=5,
        height=175,
        width=400,
    )
    goto_eu = CTkButton(
        goto_container,
        text="Go to Europe [ 1 ]",
        command=lambda: init_quiz("europe"),
        fg_color=COLOUR_SCHEME["BUTTON"],
        hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
    )
    goto_eu.place(relx=0.25, rely=0.25, anchor="c")

    goto_af = CTkButton(
        goto_container,
        text="Go to Africa [ 2 ]",
        command=lambda: init_quiz("africa"),
        fg_color=COLOUR_SCHEME["BUTTON"],
        hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
    )
    goto_af.place(relx=0.25, rely=0.5, anchor="c")

    goto_sa = CTkButton(
        goto_container,
        text="Go to South America [ 3 ]",
        command=lambda: init_quiz("south america"),
        fg_color=COLOUR_SCHEME["BUTTON"],
        hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
    )
    goto_sa.place(relx=0.25, rely=0.75, anchor="c")

    goto_as = CTkButton(
        goto_container,
        text="Go to Asia [ 4 ]",
        command=lambda: init_quiz("asia"),
        fg_color=COLOUR_SCHEME["BUTTON"],
        hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
    )
    goto_as.place(relx=0.75, rely=0.25, anchor="c")

    goto_oc = CTkButton(
        goto_container,
        text="Go to Oceania [ 5 ]",
        command=lambda: init_quiz("oceania"),
        fg_color=COLOUR_SCHEME["BUTTON"],
        hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
    )
    goto_oc.place(relx=0.75, rely=0.5, anchor="c")
    goto_container.place(relx=0.5, rely=0.5775, anchor="c")

    ap_mode = StringVar()
    appearance_seg_button = CTkSegmentedButton(
        container,
        values=[mode + " " + AP_MODE_KEYBIND_MAP[mode] for mode in AP_MODES],
        variable=ap_mode,
        command=lambda sel: change_appearance_mode(sel[:-6]),
        selected_color=COLOUR_SCHEME["BUTTON"],
        selected_hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
        unselected_hover_color=COLOUR_SCHEME["UNSEL_BUTTON_HOVER"],
    )
    cfg_ap_mode = cfg.get("program", "appearance")
    appearance_seg_button.set(
        f"{cfg_ap_mode} {AP_MODE_KEYBIND_MAP[cfg_ap_mode]}"
    )
    appearance_seg_button.place(relx=0.5, rely=0.935, anchor="c")

    cb_mode = StringVar()
    cb_seg_button = CTkSegmentedButton(
        container,
        values=[mode + " " + CB_MODE_KEYBIND_MAP[mode] for mode in CB_MODES],
        variable=cb_mode,
        command=lambda sel: change_cb_mode(sel[:-6]),
        selected_color=COLOUR_SCHEME["BUTTON"],
        selected_hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
        unselected_hover_color=COLOUR_SCHEME["UNSEL_BUTTON_HOVER"],
    )
    cfg_cb_mode = cfg.get("program", "cb_mode")
    cb_seg_button.set(f"{cfg_cb_mode} {CB_MODE_KEYBIND_MAP[cfg_cb_mode]}")
    cb_seg_button.place(relx=0.5, rely=0.835, anchor="c")

    exit_button = CTkButton(
        container,
        text="Exit [ SHIFT + ESC ]",
        command=root.destroy,
        fg_color=COLOUR_SCHEME["BUTTON"],
        hover_color=COLOUR_SCHEME["BUTTON_HOVER"],
    )
    exit_button.place(relx=0.16, rely=0.05, anchor="c")
    root.bind(
        "<Shift-Escape>", lambda e: root.destroy() if on_home_menu else ""
    )

    root.bind("<Key>", lambda e: handle_keypress_keybind(e))


def main():
    global cfg, root

    cfg = ConfigParser()
    cfg.read(CFG_PATH)
    set_appearance_mode(cfg.get("program", "appearance"))

    root = CTk()
    root.geometry("500x550+0+0")
    root.title("Geo Game")

    make_main_content()

    root.mainloop()


if __name__ == "__main__":
    MAPPING_DEV_MODE = False  # turn on to do mappings
    if MAPPING_DEV_MODE:
        import pycountry_convert as pc
    first_session_init = True
    THIS_DIR = Path(__file__).resolve().parents[0]  # script directory name
    MAPPINGS_PATH = path.join(THIS_DIR, "mappings.json")
    ASSETS_PATH = path.join(THIS_DIR, "assets")
    CFG_PATH = path.join(THIS_DIR, "config.ini")

    AP_MODES = ["system", "dark", "light"]
    AP_MODE_MAP = {"s": AP_MODES[0], "d": AP_MODES[1], "l": AP_MODES[2]}
    AP_MODE_KEYBIND_MAP = {
        AP_MODES[0]: "[ S ]",
        AP_MODES[1]: "[ D ]",
        AP_MODES[2]: "[ L ]",
    }

    QUIZ_MODES = ["Click Mode", "Typed Mode"]
    QUIZ_MODE_MAP = {"t": QUIZ_MODES[1], "c": QUIZ_MODES[0]}
    QUIZ_MODE_KEYBIND_MAP = {QUIZ_MODES[0]: "[ C ]", QUIZ_MODES[1]: "[ T ]"}

    CB_MODES = ["true", "prot", "deut", "trit"]
    CB_MODE_MAP = {
        "g": CB_MODES[0],
        "h": CB_MODES[1],
        "j": CB_MODES[2],
        "k": CB_MODES[3],
    }
    CB_MODE_KEYBIND_MAP = {
        CB_MODES[0]: "[ G ]",
        CB_MODES[1]: "[ H ]",
        CB_MODES[2]: "[ J ]",
        CB_MODES[3]: "[ K ]",
    }

    COLOURS = {  # true
        CB_MODES[0]: {
            "BUTTON": "#1F6AA5",
            "BUTTON_HOVER": "#144870",
            "UNSEL_BUTTON_HOVER": "#696969",
            "POINTER": "#FFFF00",
            "WRONG": "#F50000",
            "RIGHT": "#007F00",
        },
        CB_MODES[1]: {  # prot
            "BUTTON": "#72408C",
            "BUTTON_HOVER": "#563F5A",
            "UNSEL_BUTTON_HOVER": "#696969",
            "POINTER": "#76A718",
            "WRONG": "#1A9418",
            "RIGHT": "#5180F7",
        },
        CB_MODES[2]: {  # deut
            "BUTTON": "#702298",
            "BUTTON_HOVER": "#510D92",
            "UNSEL_BUTTON_HOVER": "#696969",
            "POINTER": "#82AF2C",
            "WRONG": "#16B159",
            "RIGHT": "#4B6EC5",
        },
        CB_MODES[3]: {  # trit
            "BUTTON": "#15747B",
            "BUTTON_HOVER": "#244D56",
            "UNSEL_BUTTON_HOVER": "#696969",
            "POINTER": "#B322B3",
            "WRONG": "#D41B2C",
            "RIGHT": "#27448E",
        },
    }

    main()
