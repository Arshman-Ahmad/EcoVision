import streamlit as st

PRIMARY = "#00c853"
BLUE    = "#00b0ff"
RED     = "#ff5252"
AMBER   = "#ffab00"
GREEN2  = "#4caf50"


def _section_header(title: str):
    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:10px; margin:28px 0 16px 0;">
            <div style="width:4px; height:28px; background:{PRIMARY}; border-radius:2px;
                        box-shadow:0 0 8px {PRIMARY}80;"></div>
            <h3 style="color:#e8f5e9; margin:0; font-size:1.25rem;">{title}</h3>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _info_card(icon: str, title: str, body: str, color: str = PRIMARY):
    st.markdown(
        f"""
        <div style="background:#111811; border:1px solid rgba(0,200,83,0.15);
                    border-top:3px solid {color}; border-radius:12px;
                    padding:18px 16px; height:100%;
                    box-shadow:0 4px 12px rgba(0,0,0,0.3);">
            <div style="font-size:2rem; margin-bottom:8px;
                        filter:drop-shadow(0 0 6px {color}60);">{icon}</div>
            <div style="font-weight:700; color:{color}; font-size:1rem;
                        margin-bottom:8px;">{title}</div>
            <div style="font-size:0.88rem; color:#81c784; line-height:1.6;">{body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _mistake_card(icon: str, title: str, problem: str, fix: str):
    st.markdown(
        f"""
        <div style="background:#0d1500; border:1px solid rgba(255,171,0,0.2);
                    border-left:4px solid {AMBER}; border-radius:10px;
                    padding:14px 18px; margin-bottom:10px;">
            <div style="display:flex; align-items:center; gap:10px; margin-bottom:8px;">
                <span style="font-size:1.5rem;">{icon}</span>
                <span style="font-weight:700; color:#e8f5e9;">{title}</span>
            </div>
            <div style="font-size:0.87rem; color:#81c784; margin-bottom:4px;">
                <span style="color:{RED}; font-weight:600;">Problem: </span>{problem}
            </div>
            <div style="font-size:0.87rem; color:#81c784;">
                <span style="color:{PRIMARY}; font-weight:600;">Fix: </span>{fix}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _benefit_card(col, icon: str, title: str, stat: str, desc: str, color: str = PRIMARY):
    col.markdown(
        f"""
        <div style="background:#111811; border:1px solid rgba(0,200,83,0.15);
                    border-top:4px solid {color}; border-radius:12px;
                    padding:20px 16px; text-align:center; height:100%;">
            <div style="font-size:2.4rem; filter:drop-shadow(0 0 8px {color}60);">{icon}</div>
            <div style="font-size:1.5rem; font-weight:800; color:{color};
                        margin:8px 0 4px 0;">{stat}</div>
            <div style="font-weight:700; color:#e8f5e9; margin-bottom:6px;">{title}</div>
            <div style="font-size:0.83rem; color:#81c784; line-height:1.55;">{desc}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _ewaste_stat(col, stat: str, label: str, color: str = AMBER):
    col.markdown(
        f"""
        <div style="background:#1a1500; border:1px solid rgba(255,171,0,0.2);
                    border-top:3px solid {color}; border-radius:12px;
                    padding:16px 14px; text-align:center;">
            <div style="font-size:1.6rem; font-weight:800; color:{color};">{stat}</div>
            <div style="font-size:0.78rem; color:#81c784; margin-top:4px;">{label}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render():
    # Hero
    st.markdown(
        """
        <div style="text-align:center; padding:30px 0 20px 0;">
            <div style="font-size:3.5rem; filter:drop-shadow(0 0 20px #00c853);">📚</div>
            <h1 style="color:#00c853; font-size:2rem; margin:10px 0 6px 0; font-weight:800;">
                Learn
            </h1>
            <p style="color:#81c784; font-size:1.05rem; margin:0;">
                Let's Build a Cleaner Future 🌍
            </p>
        </div>
        <hr style="border:none; border-top:1px solid rgba(0,200,83,0.2); margin:12px 0 8px 0;">
        """,
        unsafe_allow_html=True,
    )

    # ── Why segregate? ────────────────────────────────────────────────────────
    _section_header("🌍 Why Segregate Waste?")
    st.markdown(
        """
        <div style="background:#0d1a0d; border:1px solid rgba(0,200,83,0.2);
                    border-radius:12px; padding:18px 22px; font-size:0.95rem;
                    color:#81c784; line-height:1.75;">
            Waste segregation is the <b style="color:#e8f5e9;">first and most important step</b>
            in responsible waste management. When we separate organic, recyclable and
            non-recyclable waste at the source, we make it possible for each stream to be
            processed correctly — reducing landfill, cutting greenhouse gas emissions, and
            conserving natural resources.<br><br>
            <b style="color:#00c853;">Did you know?</b>
            Mixing food waste with recyclables contaminates the entire batch — meaning
            perfectly recyclable paper, plastic and glass gets sent straight to landfill.
            A few seconds of sorting can save kilograms of material.
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── What can be recycled? ─────────────────────────────────────────────────
    _section_header("♻️ What Can Be Recycled?")
    recyclables = [
        ("🧴", "Plastic",    BLUE,
         "Bottles, containers, packaging. Rinse thoroughly — #1 (PET) and #2 (HDPE) widely accepted."),
        ("📰", "Paper",      BLUE,
         "Newspapers, office paper, magazines. Keep dry — wet or greasy paper can't be recycled."),
        ("🍾", "Glass",      BLUE,
         "Bottles and jars any colour. Rinse out residue. No broken glass, mirrors, or windows."),
        ("🥫", "Metal",      BLUE,
         "Steel and aluminium cans. Rinse before recycling. Aluminium is infinitely recyclable."),
        ("📦", "Cardboard",  BLUE,
         "Flatten all boxes. Remove tape and polystyrene. Avoid waxed or laminated cardboard."),
        ("🍌", "Organic",    PRIMARY,
         "Food scraps, peels, coffee grounds, eggshells. Compost or green bin — never mix."),
    ]

    cols = st.columns(3)
    for idx, (icon, title, color, body) in enumerate(recyclables):
        with cols[idx % 3]:
            _info_card(icon, title, body, color)
        if idx % 3 == 2 and idx < len(recyclables) - 1:
            st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
            cols = st.columns(3)

    # ── Common mistakes ───────────────────────────────────────────────────────
    _section_header("⚠️ Common Recycling Mistakes")
    _mistake_card(
        "🍕", "Greasy or Food-Stained Packaging",
        "Oil and food residue contaminates the entire recycling batch.",
        "Remove food completely, or compost the packaging instead.",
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

    # ── Benefits of recycling ─────────────────────────────────────────────────
    _section_header("🌱 Benefits of Recycling")
    b1, b2, b3, b4 = st.columns(4)
    _benefit_card(b1, "♻️", "Saves Resources",  "95%",
                  "less energy to recycle aluminium vs. raw ore production.", PRIMARY)
    _benefit_card(b2, "🏔️", "Reduces Landfill", "1 tonne",
                  "of recycled paper saves 3m³ of landfill and 17 trees.", GREEN2)
    _benefit_card(b3, "🌡️", "Cuts Emissions",   "↓ CO₂",
                  "Recycling one glass bottle saves energy to power a laptop 30 min.", BLUE)
    _benefit_card(b4, "💼", "Creates Jobs",     "×3",
                  "Recycling creates up to 3× more jobs per tonne than landfilling.", AMBER)

    # ── E-Waste Awareness ─────────────────────────────────────────────────────
    _section_header("⚡ E-Waste Awareness in Pakistan")
    st.markdown(
        """
        <div style="background:#1a1500; border:1px solid rgba(255,171,0,0.2);
                    border-radius:12px; padding:18px 22px; font-size:0.93rem;
                    color:#81c784; line-height:1.75; margin-bottom:16px;">
            Pakistan generates over <b style="color:#ffab00;">50,000 tonnes</b> of e-waste annually,
            yet only a small fraction is formally recycled. Electronic waste contains
            <b style="color:#ff5252;">hazardous materials</b> including lead, mercury, cadmium, and
            brominated flame retardants that can contaminate soil and water if improperly disposed.
            <br><br>
            The informal recycling sector — while providing livelihoods — often lacks protective
            equipment, exposing workers to toxic chemicals. Formal e-waste management channels
            in cities like Karachi, Lahore, and Islamabad are growing but remain underutilised.
        </div>
        """,
        unsafe_allow_html=True,
    )

    e1, e2, e3, e4 = st.columns(4)
    _ewaste_stat(e1, "50K+",  "Tonnes e-waste/year",    AMBER)
    _ewaste_stat(e2, "7.2kg", "Per capita e-waste",     RED)
    _ewaste_stat(e3, "200kg", "CO₂ saved per laptop",   PRIMARY)
    _ewaste_stat(e4, "95%",   "Recoverable materials",  BLUE)

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    ewaste_tips = [
        ("📱", "Mobile Phones",
         "Pakistan has 180M+ mobile users. Old phones contain gold, silver and copper. "
         "Proper recycling recovers these precious metals."),
        ("🖥️", "Computers & Laptops",
         "A typical laptop contains over 40 elements. Batteries require special disposal "
         "due to lithium content. Use certified e-waste facilities."),
        ("🧊", "Home Appliances",
         "Old refrigerators may contain CFCs and HFCs — potent greenhouse gases. "
         "Never crush or incinerate — use authorised recyclers."),
    ]
    tips_cols = st.columns(3)
    for col, (icon, title, body) in zip(tips_cols, ewaste_tips):
        with col:
            _info_card(icon, title, body, AMBER)

    # ── CTA Banner ────────────────────────────────────────────────────────────
    st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
    st.markdown(
        f"""
        <div style="background:linear-gradient(135deg,rgba(0,200,83,0.12),rgba(0,150,36,0.08));
                    border:1px solid rgba(0,200,83,0.25); border-radius:14px;
                    padding:28px 32px; text-align:center;">
            <div style="font-size:2rem; margin-bottom:10px;
                        filter:drop-shadow(0 0 12px #00c853);">🌿</div>
            <div style="font-size:1.2rem; font-weight:800; color:#00c853; margin-bottom:8px;">
                Ready to make a difference?
            </div>
            <div style="font-size:0.92rem; color:#81c784; line-height:1.65;">
                Use <b style="color:#e8f5e9;">Scan Waste</b> or
                <b style="color:#e8f5e9;">Scan Dustbin</b> to instantly classify your waste,
                or try the <b style="color:#ffab00;">⚡ E-Waste Analyzer</b> for your old electronics.
                Every responsible action counts.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
