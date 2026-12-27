"""Custom CSS and visual identity helpers for CampusMind AI."""

from __future__ import annotations

import streamlit as st


def inject_custom_css(theme_mode: str = "Dark") -> None:
    """Inject modern SaaS-grade CSS supporting Dark and Light themes."""
    if theme_mode == "Light":
        bg_primary = "#F8FAFC"
        bg_card = "#FFFFFF"
        bg_subtle = "#F1F5F9"
        text_primary = "#0F172A"
        text_muted = "#475569"
        border_color = "#E2E8F0"
        accent = "#2563EB"
        accent_soft = "rgba(37, 99, 235, 0.10)"
        success_bg = "rgba(16, 185, 129, 0.12)"
        success_text = "#047857"
        warn_bg = "rgba(245, 158, 11, 0.12)"
        warn_text = "#B45309"
    else:
        bg_primary = "#0B1120"
        bg_card = "#111827"
        bg_subtle = "#1E293B"
        text_primary = "#F8FAFC"
        text_muted = "#94A3B8"
        border_color = "#1E293B"
        accent = "#3B82F6"
        accent_soft = "rgba(59, 130, 246, 0.15)"
        success_bg = "rgba(16, 185, 129, 0.15)"
        success_text = "#34D399"
        warn_bg = "rgba(245, 158, 11, 0.15)"
        warn_text = "#FBBF24"

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        .stApp {{
            background-color: {bg_primary};
            color: {text_primary};
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }}
        .cm-hero {{
            background: linear-gradient(135deg, {accent_soft}, rgba(14, 165, 233, 0.08));
            border: 1px solid {border_color};
            border-radius: 16px;
            padding: 1.5rem 1.75rem;
            margin-bottom: 1.25rem;
        }}
        .cm-hero-title {{
            font-size: 1.75rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            margin: 0;
            color: {text_primary};
        }}
        .cm-hero-sub {{
            font-size: 0.95rem;
            color: {text_muted};
            margin-top: 0.35rem;
            margin-bottom: 0;
        }}
        .cm-card {{
            background-color: {bg_card};
            border: 1px solid {border_color};
            border-radius: 12px;
            padding: 1.1rem 1.25rem;
            margin-bottom: 0.85rem;
        }}
        .cm-metric-label {{
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {text_muted};
            font-weight: 600;
        }}
        .cm-metric-value {{
            font-size: 1.55rem;
            font-weight: 700;
            color: {text_primary};
            margin-top: 0.25rem;
        }}
        .cm-badge-ok {{
            display: inline-block;
            padding: 0.2rem 0.6rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            background: {success_bg};
            color: {success_text};
        }}
        .cm-badge-warn {{
            display: inline-block;
            padding: 0.2rem 0.6rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            background: {warn_bg};
            color: {warn_text};
        }}
        .cm-citation-card {{
            background-color: {bg_subtle};
            border-left: 3px solid {accent};
            border-radius: 8px;
            padding: 0.75rem 1rem;
            margin-top: 0.5rem;
            font-size: 0.88rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
