"""Paleta única para la aplicación, independiente del tema del sistema."""
import gradio as gr


COLORS = {
    "bg": "#0b1017",
    "surface": "#121b26",
    "surface-2": "#182330",
    "surface-3": "#1f2d3c",
    "ink": "#edf2f7",
    "ink-2": "#c3cedb",
    "muted": "#9cacc0",
    "line": "#2b3b4f",
    "line-strong": "#455971",
    "accent": "#c6f580",
    "accent-soft": "#243523",
    "accent-ink": "#d9ffad",
    "on-accent": "#14200d",
    "teal": "#7edbc4",
    "ok": "#94e5b5",
    "ok-soft": "#152c24",
    "ok-line": "#335d49",
    "warn": "#f3ce87",
    "warn-soft": "#30281b",
    "warn-line": "#685335",
    "bad": "#ffaaa1",
    "bad-soft": "#321f25",
    "bad-line": "#75434b",
}

DARK_CSS = ":root, .dark, .gradio-container {\n" + "\n".join(
    f"  --{name}: {value};" for name, value in COLORS.items()
) + """
  color-scheme: dark;
  --bg-tint-a: rgba(101, 133, 179, .065);
  --bg-tint-b: rgba(137, 174, 107, .045);
  --sh-1: 0 1px 3px rgba(0, 0, 0, .22);
  --sh-2: 0 5px 18px rgba(0, 0, 0, .2);
  --sh-3: 0 12px 30px rgba(0, 0, 0, .28);
  --sh-accent: 0 4px 18px rgba(142, 193, 84, .12);
}
html, body { color-scheme: dark !important; background: var(--bg) !important; }
.gradio-container input, .gradio-container textarea, .gradio-container select {
  color-scheme: dark; caret-color: var(--accent); accent-color: var(--accent);
}
.gradio-container input::placeholder, .gradio-container textarea::placeholder {
  color: var(--muted) !important; opacity: .85;
}
.gradio-container :focus-visible { outline-color: var(--accent); }
.gradio-container ::selection { background: var(--accent-soft); color: var(--accent-ink); }
.gradio-container { scrollbar-color: var(--line-strong) var(--surface); }
.gradio-container .cm-editor, .gradio-container .cm-gutters {
  background: var(--surface-2) !important; color: var(--ink-2) !important;
}
.gradio-container .cm-activeLine, .gradio-container .cm-activeLineGutter {
  background: var(--surface-3) !important;
}
.gradio-container [role="listbox"] {
  background: var(--surface-2) !important; color: var(--ink) !important;
  border-color: var(--line-strong) !important;
}
"""


def dark_theme():
    """Misma paleta nativa en las ramas light/dark de Gradio, sin superficies claras."""
    c = COLORS
    values = {
        "body_background_fill": c["bg"], "body_text_color": c["ink"],
        "body_text_color_subdued": c["muted"],
        "background_fill_primary": c["surface"], "background_fill_secondary": c["surface-2"],
        "border_color_primary": c["line"], "border_color_accent": c["accent"],
        "border_color_accent_subdued": c["line-strong"], "color_accent_soft": c["accent-soft"],
        "link_text_color": c["accent"], "link_text_color_hover": c["accent-ink"],
        "link_text_color_active": c["accent-ink"], "link_text_color_visited": c["teal"],
        "code_background_fill": c["surface-2"],
        "block_background_fill": c["surface"], "block_border_color": c["line"],
        "block_info_text_color": c["muted"], "block_label_background_fill": "transparent",
        "block_label_text_color": c["muted"], "block_title_background_fill": "transparent",
        "block_title_text_color": c["muted"], "panel_background_fill": c["surface"],
        "panel_border_color": c["line"], "accordion_text_color": c["ink"],
        "input_background_fill": c["surface-2"], "input_background_fill_focus": c["surface-2"],
        "input_background_fill_hover": c["surface-3"], "input_border_color": c["line"],
        "input_border_color_focus": c["accent"], "input_border_color_hover": c["line-strong"],
        "input_placeholder_color": c["muted"],
        "checkbox_background_color": c["surface-2"], "checkbox_background_color_selected": c["accent"],
        "checkbox_border_color": c["line-strong"], "checkbox_border_color_selected": c["accent"],
        "checkbox_label_background_fill": c["surface-2"],
        "checkbox_label_background_fill_hover": c["surface-3"],
        "checkbox_label_background_fill_selected": c["accent-soft"],
        "checkbox_label_border_color": c["line"], "checkbox_label_border_color_hover": c["line-strong"],
        "checkbox_label_border_color_selected": c["accent"],
        "checkbox_label_text_color": c["ink-2"], "checkbox_label_text_color_selected": c["ink"],
        "table_text_color": c["ink-2"], "table_border_color": c["line"],
        "table_even_background_fill": c["surface-2"], "table_odd_background_fill": c["surface"],
        "table_row_focus": c["surface-3"],
        "button_primary_background_fill": c["accent"], "button_primary_background_fill_hover": c["accent-ink"],
        "button_primary_border_color": c["accent"], "button_primary_border_color_hover": c["accent-ink"],
        "button_primary_text_color": c["on-accent"], "button_primary_text_color_hover": c["on-accent"],
        "button_secondary_background_fill": c["surface-2"], "button_secondary_background_fill_hover": c["surface-3"],
        "button_secondary_border_color": c["line"], "button_secondary_border_color_hover": c["line-strong"],
        "button_secondary_text_color": c["ink-2"], "button_secondary_text_color_hover": c["ink"],
        "button_cancel_background_fill": c["bad-soft"], "button_cancel_text_color": c["bad"],
        "button_cancel_border_color": c["bad-line"],
        "error_background_fill": c["bad-soft"], "error_border_color": c["bad-line"],
        "error_text_color": c["bad"], "error_icon_color": c["bad"],
        "loader_color": c["accent"], "slider_color": c["accent"], "stat_background_fill": c["surface-2"],
    }
    paired = {key + suffix: value for key, value in values.items() for suffix in ("", "_dark")}
    return gr.themes.Soft(primary_hue="lime", neutral_hue="slate").set(color_accent=c["accent"], **paired)


DARK_INIT = """() => {
    document.documentElement.classList.add('dark');
    document.body.classList.add('dark');
}"""

DARK_HEAD = '<meta name="color-scheme" content="dark"><style>html,body{background:#0b1017;color:#edf2f7;color-scheme:dark}</style>'
