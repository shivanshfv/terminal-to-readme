"""Terminal-to-README — Streamlit app.

Reads shell history, classifies commands, generates a draft README.md.
History can come from a local file, a pasted block, or an uploaded file.
"""
from __future__ import annotations

import os
from pathlib import Path

import streamlit as st

from classifier import classify
from generator import architecture_notes, build_readme
from history_reader import filter_entries, parse_history_text, read_history

st.set_page_config(page_title="Terminal-to-README", page_icon="📜", layout="wide")
st.title("📜 Terminal-to-README")
st.caption("Turn recent shell history into a draft README — setup, commands, architecture notes.")

# --- Sidebar: input source + filters ---
with st.sidebar:
    st.header("History source")
    source = st.radio(
        "Where should the commands come from?",
        ("Read local file", "Paste", "Upload file"),
        index=0,
        help="Use 'Paste' or 'Upload' when running the app on a server (no access to your shell history file).",
    )

    history_path = ""
    pasted_text = ""
    uploaded_text = ""

    if source == "Read local file":
        history_path = st.text_input("History file", value="~/.zsh_history")
    elif source == "Paste":
        pasted_text = st.text_area(
            "Paste your shell history",
            height=180,
            placeholder="one command per line",
            help="On macOS/Linux, run: `tail -500 ~/.zsh_history` and paste the result.",
        )
    else:
        uploaded = st.file_uploader("Upload a history file", type=None)
        if uploaded is not None:
            uploaded_text = uploaded.read().decode("utf-8", errors="replace")

    st.header("History window")
    last_n = st.slider("Last N commands", min_value=20, max_value=2000, value=300, step=20)

    st.markdown("**Scope (optional)**")
    use_cd_scope = st.checkbox("Only commands run after the most recent `cd` into a path", value=False)
    cd_scope_path = ""
    if use_cd_scope:
        cd_scope_path = st.text_input("cd target (absolute or ~ path)", value="")

    st.markdown("**Filters**")
    drop_noise = st.checkbox("Drop noise (cd/ls/clear/...)", value=True)
    extra_excludes_raw = st.text_area(
        "Extra exclude substrings (one per line)",
        value="",
        height=80,
        help="Drop any command containing any of these strings.",
    )

    st.markdown("**Output**")
    include_git = st.checkbox("Include git commands in classification", value=False)
    include_misc = st.checkbox("Include 'Other' commands section in README", value=False)

extra_excludes = tuple(s.strip() for s in extra_excludes_raw.splitlines() if s.strip())

# --- Load history from the chosen source ---
if source == "Read local file":
    entries_all = read_history(history_path) if history_path else []
elif source == "Paste":
    entries_all = parse_history_text(pasted_text) if pasted_text.strip() else []
else:
    entries_all = parse_history_text(uploaded_text) if uploaded_text.strip() else []

filtered = filter_entries(
    entries_all,
    last_n=last_n,
    exclude_substrings=extra_excludes,
    drop_noise=drop_noise,
    scope_to_last_cd=(cd_scope_path or None) if use_cd_scope else None,
)

cols = st.columns(3)
cols[0].metric("Total entries", len(entries_all))
cols[1].metric("After filter", len(filtered))
cols[2].metric("Unique", len({e.command for e in filtered}))

if not entries_all:
    if source == "Read local file":
        st.info("Add a path to a history file, or switch to **Paste** / **Upload** in the sidebar.")
    elif source == "Paste":
        st.info("Paste some commands into the sidebar to get started.")
    else:
        st.info("Upload a history file in the sidebar to get started.")

with st.expander(f"Preview filtered commands ({len(filtered)})", expanded=False):
    if filtered:
        st.code("\n".join(e.command for e in filtered), language="bash")
    else:
        st.caption("No commands matched the current filters.")

# --- Generate ---
st.markdown("---")
left, right = st.columns([2, 1])
with left:
    project_name = st.text_input(
        "Project name (for README title)",
        value=Path(cd_scope_path).name if cd_scope_path else "My Project",
    )
with right:
    generate_arch = st.checkbox(
        "Generate Architecture Notes via Claude CLI",
        value=True,
        help="Requires the `claude` CLI on PATH. If not available, this section is skipped.",
    )

if st.button("🪄 Generate README", type="primary", disabled=not filtered):
    with st.spinner("Classifying commands…"):
        buckets = classify(filtered, include_git=include_git)
    st.session_state["buckets"] = buckets

    if generate_arch:
        with st.spinner("Drafting architecture notes…"):
            arch = architecture_notes(buckets)
    else:
        arch = "_Architecture generation skipped._"
    st.session_state["architecture"] = arch

    readme = build_readme(project_name, buckets, arch, include_misc=include_misc)
    st.session_state["readme"] = readme
    st.session_state["project_name"] = project_name

# --- Output tabs ---
if "readme" in st.session_state:
    buckets = st.session_state["buckets"]
    arch = st.session_state["architecture"]
    readme = st.session_state["readme"]

    tab_setup, tab_cmds, tab_arch, tab_full = st.tabs(
        ["Setup", "Commands", "Architecture", "Full README"]
    )

    with tab_setup:
        if buckets.setup:
            st.code("\n".join(buckets.setup), language="bash")
        else:
            st.info("No setup commands detected.")

    with tab_cmds:
        for title, items in [("Run", buckets.run), ("Build", buckets.build), ("Test", buckets.test)]:
            st.subheader(title)
            if items:
                st.code("\n".join(items), language="bash")
            else:
                st.caption(f"No {title.lower()} commands detected.")
        if include_misc and buckets.misc:
            st.subheader("Other")
            st.code("\n".join(buckets.misc[:40]), language="bash")

    with tab_arch:
        st.markdown(arch)

    with tab_full:
        st.markdown(readme)
        st.download_button(
            "⬇️ Download README.md",
            data=readme,
            file_name="README.md",
            mime="text/markdown",
        )

        if source == "Read local file":
            st.markdown("**Save to project folder**")
            save_path = st.text_input(
                "Target path",
                value=os.path.join(
                    os.path.expanduser(cd_scope_path) if cd_scope_path else os.getcwd(),
                    "README.md",
                ),
                key="save_path",
            )
            overwrite = st.checkbox("Overwrite if file exists", value=False)
            if st.button("💾 Save"):
                target = Path(save_path).expanduser()
                if target.exists() and not overwrite:
                    st.error(f"{target} already exists. Tick overwrite to replace it.")
                else:
                    try:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_text(readme, encoding="utf-8")
                        st.success(f"Saved to {target}")
                    except Exception as exc:  # noqa: BLE001
                        st.error(f"Save failed: {exc}")
else:
    st.caption("Choose a source in the sidebar, then click **Generate README**.")
