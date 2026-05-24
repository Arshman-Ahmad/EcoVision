import streamlit as st

PRIMARY_GREEN = "#2E7D32"
LIGHT_GREEN   = "#4CAF50"
BLUE          = "#2196F3"
RED           = "#f44336"
AMBER         = "#FF9800"


# ── Reusable card builders ─────────────────────────────────────────────────────

def _section_header(title: str):
    st.markdown(
        f"<h3 style='color:{PRIMARY_GREEN}; border-left:4px solid {LIGHT_GREEN};"
        f"padding-left:10px; margin-top:28px;'>{title}</h3>",
        unsafe_allow_html=True,
    )


def _info_card(icon: str, title: str, body: str, color: str = PRIMARY_GREEN):
    st.markdown(
        f"""
        <div style="background:{color}10; border:1px solid {color}30;
                    border-radius:10px; padding:16px 18px; height:100%;">
            <div style="font-size:2rem; margin-bottom:6px;">{icon}</div>
            <div style="font-weight:700; color:{color}; margin-bottom:6px;
                        font-size:1rem;">{title}</div>
            <div style="font-size:0.88rem; color:#444; line-height:1.55;">{body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _mistake_card(icon: str, title: str, problem: str, fix: str):
    st.markdown(
        f"""
        <div style="background:#FFF8E1; border:1px solid {AMBER}40;
                    border-left:4px solid {AMBER}; border-radius:8px;
                    padding:14px 16px; margin-bottom:10px;">
            <div style="font-size:1.5rem; display:inline; margin-right:8px;">{icon}</div>
            <span style="font-weight:700; color:#333;">{title}</span>
            <div style="margin-top:8px; font-size:0.87rem; color:#555;">
                <span style="color:{RED}; font-weight:600;">Problem: </span>{problem}
            </div>
            <div style="margin-top:4px; font-size:0.87rem; color:#555;">
                <span style="color:{LIGHT_GREEN}; font-weight:600;">Fix: </span>{fix}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _benefit_card(col, icon: str, title: str, stat: str, desc: str):
    col.markdown(
        f"""
        <div style="background:white; border:1px solid #e0e0e0;
                    border-top:4px solid {LIGHT_GREEN}; border-radius:10px;
                    padding:18px 16px; text-align:center; height:100%;">
            <div style="font-size:2.2rem;">{icon}</div>
            <div style="font-size:1.3rem; font-weight:800; color:{PRIMARY_GREEN};
                        margin:6px 0 2px 0;">{stat}</div>
            <div style="font-weight:700; color:#333; margin-bottom:6px;">{title}</div>
            <div style="font-size:0.83rem; color:#666; line-height:1.5;">{desc}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ── Page ──────────────────────────────────────────────────────────────────────

def render():
    # Header
    st.markdown(
        f"<h1 style='color:{PRIMARY_GREEN}; margin-bottom:2px;'>"
        "📚 Let's Learn About Recycling</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='color:#555; margin-top:0; font-size:1.05rem;'>"
        "Everything you need to know to make smarter waste decisions every day."
        "</p>",
        unsafe_allow_html=True,
    )
    st.markdown("---")

    # ── Section 1: Why segregate? ─────────────────────────────────────────────
    _section_header("🌍 Why Segregate Waste?")
    st.markdown(
        """
        <div style="background:#E8F5E9; border-radius:10px; padding:18px 22px;
                    font-size:0.95rem; color:#333; line-height:1.7;">
            Waste segregation is the <b>first and most important step</b> in responsible waste
            management. When we separate organic, recyclable and non-recyclable waste at the
            source, we make it possible for each stream to be processed correctly — reducing
            the amount that ends up in landfills, cutting greenhouse gas emissions, and
            conserving the natural resources needed to make new products.<br><br>
            <b>Did you know?</b> Mixing food waste with recyclables contaminates the entire
            batch — meaning perfectly recyclable paper, plastic and glass gets sent straight
            to landfill. A few seconds of sorting can save kilograms of material.
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Section 2: What can be recycled? ──────────────────────────────────────
    _section_header("♻️ What Can Be Recycled?")
    recyclables = [
        ("🧴", "Plastic",    BLUE,
         "Bottles, containers, and packaging. Rinse thoroughly and remove caps. "
         "Check the recycling number — #1 (PET) and #2 (HDPE) are most widely accepted."),
        ("📰", "Paper",      BLUE,
         "Newspapers, cardboard, office paper, magazines. Keep it dry — "
         "wet or greasy paper (e.g. pizza boxes) cannot be recycled."),
        ("🍾", "Glass",      BLUE,
         "Bottles and jars of any colour. Rinse out residue and remove metal lids. "
         "Do not include broken glass, mirrors, or window panes."),
        ("🥫", "Metal",      BLUE,
         "Steel and aluminium cans, tins, and foil. Rinse cans before recycling. "
         "Aluminium is infinitely recyclable — recycling it uses 95% less energy."),
        ("📦", "Cardboard",  BLUE,
         "Flatten all boxes to save space. Remove tape and polystyrene inserts. "
         "Avoid waxed or laminated cardboard as these cannot be pulped."),
        ("🍌", "Organic",    LIGHT_GREEN,
         "Food scraps, fruit peels, vegetable cuttings, coffee grounds, eggshells. "
         "Compost or send to green-bin collection — never mix with dry recyclables."),
    ]

    cols = st.columns(3)
    for idx, (icon, title, color, body) in enumerate(recyclables):
        with cols[idx % 3]:
            _info_card(icon, title, body, color)
        if idx % 3 == 2:
            st.markdown("<br>", unsafe_allow_html=True)
            cols = st.columns(3)

    # ── Section 3: Common mistakes ────────────────────────────────────────────
    _section_header("⚠️ Common Recycling Mistakes")
    _mistake_card(
        "🍕", "Greasy or Food-Stained Packaging",
        "Oil and food residue contaminates the entire recycling batch.",
        "Remove food completely or compost the packaging instead.",
    )
    _mistake_card(
        "🛍️", "Plastic Bags in the Recycling Bin",
        "Thin plastic bags jam sorting machinery at recycling facilities.",
        "Return plastic bags to dedicated in-store collection points.",
    )
    _mistake_card(
        "🥤", "Liquids Left in Containers",
        "Liquid residue spoils paper and cardboard in the same batch.",
        "Empty and rinse all bottles, cans and cartons before recycling.",
    )
    _mistake_card(
        "🔋", "Batteries and Electronics in General Waste",
        "Batteries contain toxic chemicals that leach into soil and groundwater.",
        "Drop off at designated e-waste or battery collection points.",
    )

    # ── Section 4: Benefits of recycling ──────────────────────────────────────
    _section_header("🌱 Benefits of Recycling")
    b1, b2, b3, b4 = st.columns(4)
    _benefit_card(b1, "♻️", "Saves Resources",  "95%",
                  "less energy needed to recycle aluminium vs. producing it from raw ore.")
    _benefit_card(b2, "🏔️", "Reduces Landfill", "1 tonne",
                  "of recycled paper saves 3 cubic metres of landfill space and 17 trees.")
    _benefit_card(b3, "🌡️", "Cuts Emissions",   "↓ CO₂",
                  "Recycling one glass bottle saves enough energy to power a laptop for 30 min.")
    _benefit_card(b4, "💼", "Creates Jobs",     "×3",
                  "Recycling creates up to 3× more jobs per tonne than landfilling the same waste.")

    # ── Footer CTA ────────────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        f"""
        <div style="background:linear-gradient(135deg, {PRIMARY_GREEN}, {LIGHT_GREEN});
                    border-radius:12px; padding:24px 28px; text-align:center; color:white;">
            <div style="font-size:1.8rem; margin-bottom:8px;">🌿</div>
            <div style="font-size:1.2rem; font-weight:800; margin-bottom:6px;">
                Ready to make a difference?
            </div>
            <div style="font-size:0.92rem; opacity:0.92;">
                Use <b>Scan Waste</b> or <b>Scan Dustbin</b> to instantly classify
                your waste and get the right bin recommendation — every scan counts.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
