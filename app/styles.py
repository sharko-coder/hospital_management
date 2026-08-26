"""
styles.py — visual identity for MedConnect.

Design tokens:
  Colors: deep teal #0F6E6A (primary/trust), sage mint #E8F2F0 (calm surface),
          ink #1F2A2A (text), amber #E8A33D (pending/warning),
          coral #D9534F (urgent/cancelled), sky #3B82C4 (info/completed).
  Type:   Manrope for headings (geometric, confident), Inter for body/data.
  Motif:  rounded "vital card" panels with a colored left rail that encodes
          status — the one recurring signature element across both portals.
"""

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@600;700;800&family=Inter:wght@400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

h1, h2, h3, .mc-brand-title {
    font-family: 'Manrope', sans-serif !important;
    font-weight: 800 !important;
    letter-spacing: -0.02em;
    color: #123C3A;
}

/* ---------- App background ---------- */
.stApp {
    background: #F7F9F8;
}

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {
    background: #123C3A;
}
section[data-testid="stSidebar"] * {
    color: #EAF3F1 !important;
}
section[data-testid="stSidebar"] button {
    background: #0F6E6A !important;
    border: none !important;
    color: #FFFFFF !important;
    border-radius: 8px !important;
}

/* ---------- Buttons ---------- */
.stButton > button, .stFormSubmitButton > button {
    background: #0F6E6A;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    padding: 0.5rem 1.2rem;
    transition: background 0.15s ease;
}
.stButton > button:hover, .stFormSubmitButton > button:hover {
    background: #0B5551;
    color: #FFFFFF;
}

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab"] {
    font-family: 'Manrope', sans-serif;
    font-weight: 700;
    color: #5B6B6A;
}
.stTabs [aria-selected="true"] {
    color: #0F6E6A !important;
}
.stTabs [data-baseweb="tab-highlight"] {
    background-color: #0F6E6A !important;
}

/* ---------- Expanders (used as cards throughout) ---------- */
div[data-testid="stExpander"] {
    border: 1px solid #DCE8E6;
    border-radius: 12px;
    background: #FFFFFF;
    box-shadow: 0 1px 3px rgba(15, 110, 106, 0.06);
    margin-bottom: 0.6rem;
}

/* ---------- Metric cards ---------- */
div[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #DCE8E6;
    border-radius: 12px;
    padding: 1rem 1rem 0.6rem 1rem;
}

/* ---------- Chat bubbles ---------- */
div[data-testid="stChatMessage"] {
    border-radius: 14px;
}

/* ---------- Header banner ---------- */
.mc-header {
    display: flex;
    align-items: center;
    gap: 0.9rem;
    padding: 1.1rem 1.4rem;
    background: linear-gradient(120deg, #0F6E6A 0%, #14867F 100%);
    border-radius: 16px;
    margin-bottom: 1.4rem;
}
.mc-header-icon {
    font-size: 2.1rem;
    line-height: 1;
}
.mc-brand-title {
    color: #FFFFFF !important;
    font-size: 1.6rem !important;
    margin: 0 !important;
}
.mc-brand-tagline {
    color: #D7EEEA;
    font-size: 0.85rem;
    margin-top: 0.1rem;
}

/* ---------- Status badges ---------- */
.mc-badge {
    display: inline-block;
    padding: 0.18rem 0.7rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.02em;
}
.mc-badge-pending   { background: #FBEBD2; color: #92620A; }
.mc-badge-confirmed { background: #DCEFE0; color: #1E7A34; }
.mc-badge-completed { background: #DCEAF6; color: #1D5A96; }
.mc-badge-cancelled { background: #FBE0DF; color: #B23A36; }
.mc-badge-high      { background: #FBE0DF; color: #B23A36; }
.mc-badge-medium    { background: #FBEBD2; color: #92620A; }
.mc-badge-low       { background: #DCEFE0; color: #1E7A34; }

/* ---------- Landing page ---------- */
.mc-hero {
    text-align: center;
    padding: 3.5rem 1rem 3rem 1rem;
}
.mc-hero-icon { font-size: 3.2rem; }
.mc-hero h1 {
    font-size: 2.6rem !important;
    margin: 0.4rem 0 0.6rem 0 !important;
    color: #123C3A;
}
.mc-hero p {
    font-size: 1.05rem;
    color: #4E605E;
    max-width: 560px;
    margin: 0 auto;
}
.mc-feature-card {
    background: #FFFFFF;
    border: 1px solid #DCE8E6;
    border-radius: 14px;
    padding: 1.2rem;
    text-align: center;
    height: 100%;
}
.mc-feature-card .icon { font-size: 1.8rem; margin-bottom: 0.4rem; }
.mc-feature-card h4 { margin: 0.2rem 0 !important; font-size: 1rem !important; }
.mc-feature-card p { font-size: 0.85rem; color: #5B6B6A; margin: 0; }

/* ---------- Doctor cards ---------- */
.mc-doctor-card {
    background: #FFFFFF;
    border: 1px solid #DCE8E6;
    border-radius: 14px;
    padding: 1.1rem;
    box-shadow: 0 1px 3px rgba(15, 110, 106, 0.06);
    height: 100%;
}
.mc-doctor-avatar {
    width: 54px; height: 54px;
    border-radius: 50%;
    background: linear-gradient(135deg, #0F6E6A, #14867F);
    display: flex; align-items: center; justify-content: center;
    font-family: 'Manrope', sans-serif;
    font-weight: 800;
    font-size: 1.3rem;
    color: white;
    margin-bottom: 0.6rem;
}
.mc-doctor-name { font-family: 'Manrope', sans-serif; font-weight: 700; font-size: 1.05rem; margin: 0; }
.mc-doctor-spec { color: #5B6B6A; font-size: 0.85rem; margin: 0.1rem 0 0.5rem 0; }
.mc-stars { color: #E8A33D; font-size: 0.95rem; }

/* ---------- Sidebar nav ---------- */
.mc-nav-label {
    color: #9FC5C1 !important;
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-weight: 700;
    margin: 1rem 0 0.4rem 0.2rem;
}

/* ---------- Sidebar profile card ---------- */
.mc-profile-card {
    background: #14504C;
    border-radius: 12px;
    padding: 0.9rem;
    margin-bottom: 0.8rem;
}
.mc-profile-avatar {
    width: 42px; height: 42px;
    border-radius: 50%;
    background: #0F6E6A;
    display: flex; align-items: center; justify-content: center;
    font-family: 'Manrope', sans-serif;
    font-weight: 800;
    font-size: 1.1rem;
    color: white;
    margin-bottom: 0.5rem;
}
</style>
"""


def inject():
    st.markdown(CSS, unsafe_allow_html=True)


def render_header(title: str, tagline: str, icon: str = "🏥"):
    st.markdown(
        f"""
        <div class="mc-header">
            <div class="mc-header-icon">{icon}</div>
            <div>
                <p class="mc-brand-title">{title}</p>
                <p class="mc-brand-tagline">{tagline}</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


_BADGE_CLASS = {
    "Pending": "mc-badge-pending",
    "Confirmed": "mc-badge-confirmed",
    "Completed": "mc-badge-completed",
    "Cancelled": "mc-badge-cancelled",
    "High": "mc-badge-high",
    "Medium": "mc-badge-medium",
    "Low": "mc-badge-low",
}


def badge(label: str) -> str:
    """Returns an HTML pill badge for a status/urgency label. Use with st.markdown(..., unsafe_allow_html=True)."""
    css_class = _BADGE_CLASS.get(label, "mc-badge-pending")
    return f'<span class="mc-badge {css_class}">{label}</span>'


def render_stars(rating, count):
    """rating: float or None. Returns an HTML string of filled/empty stars + count."""
    if rating is None:
        return '<span class="mc-stars">No reviews yet</span>'
    full = round(rating)
    stars = "★" * full + "☆" * (5 - full)
    return f'<span class="mc-stars">{stars}</span> <span style="color:#5B6B6A; font-size:0.85rem;">{rating} ({count})</span>'


def render_doctor_card_html(initials, name, specialization, rating_html):
    return f"""
    <div class="mc-doctor-card">
        <div class="mc-doctor-avatar">{initials}</div>
        <p class="mc-doctor-name">Dr. {name}</p>
        <p class="mc-doctor-spec">{specialization or "General"}</p>
        {rating_html}
    </div>
    """


def render_sidebar_nav(pages: list, current: str, key_prefix: str = "nav"):
    """
    pages: list of (page_key, label, icon) tuples.
    Renders a button per page in the sidebar, highlighting the current one.
    Returns the newly selected page_key (or `current` if nothing clicked).
    """
    selected = current
    for page_key, label, icon in pages:
        is_current = page_key == current
        btn_label = f"{icon}  {label}" + ("  ●" if is_current else "")
        if st.sidebar.button(btn_label, key=f"{key_prefix}_{page_key}", use_container_width=True):
            selected = page_key
    return selected


def render_sidebar_profile(name: str, role: str):
    initials = "".join([p[0].upper() for p in name.split()][:2]) or "?"
    st.markdown(
        f"""
        <div class="mc-profile-card">
            <div class="mc-profile-avatar">{initials}</div>
            <div style="font-weight:700; font-size:1.05rem;">{name}</div>
            <div style="font-size:0.8rem; opacity:0.85; text-transform:capitalize;">{role} account</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
