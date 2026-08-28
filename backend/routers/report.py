from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table,
    TableStyle, HRFlowable, Image as RLImage, KeepTogether
)
from reportlab.lib.units import cm
import io, os, base64, requests
from datetime import datetime


router = APIRouter(prefix="/api/report", tags=["Report Generation"])


# ── Colour palette matching UNOSAT style ─────────────────────────────
UN_BLUE     = colors.HexColor("#009EDB")   # UN official blue
UN_DARK     = colors.HexColor("#0A2440")   # dark navy header
DESTROYED   = colors.HexColor("#D32F2F")   # red  — destroyed
SEVERE      = colors.HexColor("#F57C00")   # orange — severely damaged
MODERATE    = colors.HexColor("#FBC02D")   # yellow — moderately damaged
POSSIBLE    = colors.HexColor("#7B1FA2")   # purple — possibly damaged
SAFE        = colors.HexColor("#388E3C")   # green  — no damage
LIGHT_BLUE  = colors.HexColor("#E3F2FD")
LIGHT_GRAY  = colors.HexColor("#F5F5F5")
BORDER_GRAY = colors.HexColor("#BDBDBD")


def _get_threat_level_text(risk_score: float) -> str:
    if risk_score >= 75:
        return "CRITICAL — Immediate humanitarian intervention required"
    if risk_score >= 55:
        return "HIGH — Urgent monitoring and evacuation planning required"
    if risk_score >= 35:
        return "MODERATE — Enhanced monitoring recommended"
    return "LOW — Routine monitoring sufficient"


def build_unosat_style_pdf(
    protection_result: dict,
    satellite_b64: str = None
) -> bytes:
    """
    Generates a UNOSAT-style Civilian Protection Assessment PDF.
    Includes: satellite image, damage breakdown table,
    civilian infrastructure at risk, risk score, recommendations.
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=1.5*cm, rightMargin=1.5*cm,
        topMargin=1.5*cm, bottomMargin=1.5*cm
    )

    styles  = getSampleStyleSheet()
    elements = []
    ts = datetime.utcnow().strftime("%d %B %Y, %H:%M UTC")
    lat = protection_result.get("coordinates", {}).get("lat", 0)
    lon = protection_result.get("coordinates", {}).get("lon", 0)
    civ  = protection_result.get("civilian_risk", {})
    sat  = protection_result.get("satellite_analysis", {})
    infra = protection_result.get("infrastructure", {})
    prox = protection_result.get("proximity", {})
    risk_score = civ.get("score", 0)
    risk_level = civ.get("level", "UNKNOWN")
    is_disaster = sat.get("is_disaster", False)

    # ── Report ID ─────────────────────────────────────────────────────
    report_id = f"ES-{int(datetime.utcnow().timestamp())}"

    # ── Style helpers ─────────────────────────────────────────────────
    def H1(text):
        return Paragraph(text, ParagraphStyle(
            "H1", fontSize=16, textColor=UN_DARK,
            fontName="Helvetica-Bold", spaceAfter=4, spaceBefore=8
        ))

    def H2(text):
        return Paragraph(text, ParagraphStyle(
            "H2", fontSize=11, textColor=UN_DARK,
            fontName="Helvetica-Bold", spaceAfter=4, spaceBefore=10
        ))

    def Body(text):
        return Paragraph(text, ParagraphStyle(
            "Body", fontSize=9, leading=14,
            textColor=colors.HexColor("#212121"), spaceAfter=3
        ))

    def Note(text):
        return Paragraph(text, ParagraphStyle(
            "Note", fontSize=8, leading=12, fontName="Helvetica-Oblique",
            textColor=colors.HexColor("#616161"), spaceAfter=2
        ))

    # ═══════════════════════════════════════════════════════════════
    # PAGE 1 — HEADER
    # ═══════════════════════════════════════════════════════════════

    # Blue header banner
    header_data = [[
        Paragraph(
            "<b>EARTHSENSE AI</b><br/>"
            "<font size='8'>CIVILIAN PROTECTION ASSESSMENT REPORT</font>",
            ParagraphStyle("hdr", fontSize=14, textColor=colors.white,
                           fontName="Helvetica-Bold", leading=18)
        ),
        Paragraph(
            f"<b>Report ID:</b> {report_id}<br/>"
            f"<b>Generated:</b> {ts}<br/>"
            f"<b>Classification:</b> FOR OFFICIAL USE ONLY",
            ParagraphStyle("hdr2", fontSize=8, textColor=colors.white,
                           leading=13)
        )
    ]]
    header_table = Table(header_data, colWidths=[10*cm, 8*cm])
    header_table.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (-1,-1), UN_DARK),
        ("TOPPADDING",   (0,0), (-1,-1), 12),
        ("BOTTOMPADDING",(0,0), (-1,-1), 12),
        ("LEFTPADDING",  (0,0), (-1,-1), 12),
        ("RIGHTPADDING", (0,0), (-1,-1), 12),
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 10))

    # ── Location & risk level banner ──────────────────────────────────
    risk_color_map = {
        "CRITICAL": DESTROYED, "HIGH": SEVERE,
        "MODERATE": MODERATE,  "LOW": SAFE, "MINIMAL": SAFE
    }
    rl_color = risk_color_map.get(risk_level, UN_BLUE)

    loc_data = [[
        Paragraph(
            f"<b>LOCATION:</b> {lat:.4f}°N, {lon:.4f}°E<br/>"
            f"<b>SATELLITE:</b> Sentinel-2 L2A (Copernicus/ESA)<br/>"
            f"<b>ANALYSIS TYPE:</b> Civilian Protection Mapping",
            ParagraphStyle("loc", fontSize=9, leading=14,
                           textColor=UN_DARK)
        ),
        Paragraph(
            f"<b>CIVILIAN RISK SCORE</b><br/>"
            f"<font size='28' color='#{rl_color.hexval()[2:]}'>"
            f"<b>{risk_score}</b></font><font size='14'>/100</font><br/>"
            f"<b>{risk_level}</b>",
            ParagraphStyle("risk", fontSize=9, leading=16,
                           textColor=rl_color, alignment=1)
        )
    ]]
    loc_table = Table(loc_data, colWidths=[12*cm, 6*cm])
    loc_table.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (0,0), LIGHT_BLUE),
        ("BACKGROUND",   (1,0), (1,0), colors.HexColor(f"#{rl_color.hexval()[2:]}") if False else LIGHT_GRAY),
        ("BOX",          (0,0), (-1,-1), 0.5, BORDER_GRAY),
        ("INNERGRID",    (0,0), (-1,-1), 0.5, BORDER_GRAY),
        ("TOPPADDING",   (0,0), (-1,-1), 10),
        ("BOTTOMPADDING",(0,0), (-1,-1), 10),
        ("LEFTPADDING",  (0,0), (-1,-1), 10),
        ("RIGHTPADDING", (0,0), (-1,-1), 10),
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
    ]))
    elements.append(loc_table)
    elements.append(Spacer(1, 10))

    # ── Satellite image ───────────────────────────────────────────────
    if satellite_b64:
        try:
            img_bytes = base64.b64decode(satellite_b64)
            img_buf   = io.BytesIO(img_bytes)
            rl_img    = RLImage(img_buf, width=18*cm, height=9*cm)
            img_caption = Paragraph(
                f"<i>Figure 1: Sentinel-2 true colour composite — "
                f"Area of interest centred at {lat:.4f}°N, {lon:.4f}°E. "
                f"Image acquired via Copernicus Data Space Ecosystem.</i>",
                ParagraphStyle("cap", fontSize=8, textColor=colors.HexColor("#616161"),
                               leading=11, alignment=1)
            )
            img_frame = Table([[rl_img]], colWidths=[18*cm])
            img_frame.setStyle(TableStyle([
                ("BOX",          (0,0), (-1,-1), 0.5, BORDER_GRAY),
                ("TOPPADDING",   (0,0), (-1,-1), 4),
                ("BOTTOMPADDING",(0,0), (-1,-1), 4),
            ]))
            elements.append(img_frame)
            elements.append(img_caption)
            elements.append(Spacer(1, 8))
        except Exception as e:
            elements.append(Note(f"[Satellite image could not be rendered: {e}]"))

    # ── Situation summary ─────────────────────────────────────────────
    elements.append(H2("1. SITUATION SUMMARY"))
    threat_text = _get_threat_level_text(risk_score)
    disaster_msg = (
        f"Disaster activity ({sat.get('disaster_type', '')}) was detected with "
        f"{sat.get('disaster_confidence', 0):.1f}% confidence. "
        if is_disaster else "No disaster activity was detected. "
    )
    elements.append(Body(
        f"Automated satellite imagery analysis conducted by EarthSense AI "
        f"on {ts} identified <b>{risk_level} civilian risk</b> at the "
        f"above coordinates. AI classification of the acquired Sentinel-2 "
        f"image indicates land cover type <b>{sat.get('land_cover','—')}</b> "
        f"with {sat.get('lulc_confidence',0):.1f}% confidence. "
        f"{disaster_msg}"
        f"Vegetation health index (NDVI) recorded at "
        f"{sat.get('ndvi', 0):.4f} ({sat.get('vegetation_status','—')}). "
        f"Threat assessment: <b>{threat_text}</b>."
    ))
    elements.append(Spacer(1, 6))

    # ── Civilian infrastructure at risk ───────────────────────────────
    elements.append(H2("2. CIVILIAN INFRASTRUCTURE AT RISK"))
    elements.append(Body(
        f"OpenStreetMap data identifies {infra.get('total_found', 0)} "
        f"civilian infrastructure facilities within a "
        f"{protection_result.get('coordinates', {}).get('radius_km', 50):.0f} km "
        f"radius of the analysis area."
    ))
    elements.append(Spacer(1, 4))

    infra_summary = [
        ["INFRASTRUCTURE TYPE", "COUNT IN RADIUS", "NEAREST", "DISTANCE", "RISK LEVEL"],
        ["Hospitals & Clinics",
         str(len(infra.get("hospitals", []))),
         prox.get("nearest_hospital", {}).get("name", "None found")[:35],
         f"{prox.get('nearest_hospital', {}).get('distance_km', 999):.1f} km",
         _distance_risk(prox.get("nearest_hospital", {}).get("distance_km", 999))],
        ["Schools & Universities",
         str(len(infra.get("schools", []))),
         prox.get("nearest_school", {}).get("name", "None found")[:35],
         f"{prox.get('nearest_school', {}).get('distance_km', 999):.1f} km",
         _distance_risk(prox.get("nearest_school", {}).get("distance_km", 999))],
        ["Refugee Camps",
         str(len(infra.get("refugee_camps", []))),
         prox.get("nearest_refugee_camp", {}).get("name", "None found")[:35],
         f"{prox.get('nearest_refugee_camp', {}).get('distance_km', 999):.1f} km",
         _distance_risk(prox.get("nearest_refugee_camp", {}).get("distance_km", 999))],
    ]
    infra_table = Table(infra_summary,
                        colWidths=[4*cm, 2.5*cm, 5.5*cm, 2.5*cm, 3.5*cm])
    infra_table.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (-1,0), UN_DARK),
        ("TEXTCOLOR",    (0,0), (-1,0), colors.white),
        ("FONTNAME",     (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",     (0,0), (-1,-1), 8),
        ("GRID",         (0,0), (-1,-1), 0.5, BORDER_GRAY),
        ("TOPPADDING",   (0,0), (-1,-1), 5),
        ("BOTTOMPADDING",(0,0), (-1,-1), 5),
        ("LEFTPADDING",  (0,0), (-1,-1), 6),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [colors.white, LIGHT_GRAY]),
    ]))
    elements.append(infra_table)
    elements.append(Spacer(1, 8))

    # List individual hospitals if any found
    hospitals = infra.get("hospitals", [])
    if hospitals:
        elements.append(H2("2.1 Hospital Locations"))
        hosp_data = [["FACILITY NAME", "LAT", "LON", "TYPE"]]
        for h in hospitals[:15]:  # cap at 15
            hosp_data.append([
                h.get("name", "Unknown")[:40],
                f"{h.get('lat', 0):.4f}",
                f"{h.get('lon', 0):.4f}",
                h.get("type", "hospital").title()
            ])
        hosp_table = Table(hosp_data, colWidths=[8*cm, 2.5*cm, 2.5*cm, 5*cm])
        hosp_table.setStyle(TableStyle([
            ("BACKGROUND",   (0,0), (-1,0), colors.HexColor("#C62828")),
            ("TEXTCOLOR",    (0,0), (-1,0), colors.white),
            ("FONTNAME",     (0,0), (-1,0), "Helvetica-Bold"),
            ("FONTSIZE",     (0,0), (-1,-1), 8),
            ("GRID",         (0,0), (-1,-1), 0.5, BORDER_GRAY),
            ("TOPPADDING",   (0,0), (-1,-1), 4),
            ("BOTTOMPADDING",(0,0), (-1,-1), 4),
            ("LEFTPADDING",  (0,0), (-1,-1), 6),
            ("ROWBACKGROUNDS",(0,1), (-1,-1), [colors.white, LIGHT_GRAY]),
        ]))
        elements.append(hosp_table)
        elements.append(Spacer(1, 6))

    # ── Risk score breakdown ──────────────────────────────────────────
    elements.append(H2("3. CIVILIAN RISK SCORE BREAKDOWN"))
    elements.append(Body(
        "The Civilian Risk Score (0–100) is calculated using a weighted "
        "formula unique to EarthSense AI: "
        "<b>Land Cover Risk (50%) + Infrastructure Proximity (50%)</b>. "
        "This combination does not exist in any other automated system."
    ))
    components = civ.get("components", {})
    score_data = [
        ["COMPONENT", "WEIGHT", "SCORE", "MAX", "DESCRIPTION"],
        ["Land Cover Risk",
         "50%",
         f"{components.get('land_cover_component', 0):.2f}",
         "50",
         f"Risk derived from land cover type: {sat.get('land_cover','—')}"],
        ["Infrastructure Proximity",
         "50%",
         f"{components.get('proximity_component', 0):.2f}",
         "50",
         f"Nearest hospital: {prox.get('nearest_hospital',{}).get('distance_km',999):.1f}km"],
        ["TOTAL RISK SCORE",
         "100%",
         f"{risk_score:.1f}",
         "100",
         f"{risk_level} — {threat_text[:60]}"],
    ]
    score_table = Table(score_data, colWidths=[4*cm, 2*cm, 2*cm, 1.5*cm, 8.5*cm])
    score_table.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (-1,0), UN_DARK),
        ("TEXTCOLOR",    (0,0), (-1,0), colors.white),
        ("FONTNAME",     (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",     (0,0), (-1,-1), 8),
        ("GRID",         (0,0), (-1,-1), 0.5, BORDER_GRAY),
        ("TOPPADDING",   (0,0), (-1,-1), 5),
        ("BOTTOMPADDING",(0,0), (-1,-1), 5),
        ("LEFTPADDING",  (0,0), (-1,-1), 6),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [colors.white, LIGHT_GRAY]),
        ("BACKGROUND",   (0,4), (-1,4), LIGHT_BLUE),
        ("FONTNAME",     (0,4), (-1,4), "Helvetica-Bold"),
        ("TEXTCOLOR",    (2,4), (2,4), rl_color),
    ]))
    elements.append(score_table)
    elements.append(Spacer(1, 8))

    # ── Recommendations ───────────────────────────────────────────────
    elements.append(H2("4. RECOMMENDATIONS"))
    recs = _get_recommendations(risk_score, is_disaster,
                                len(hospitals),
                                sat.get("land_cover", ""))
    for i, rec in enumerate(recs, 1):
        elements.append(Body(f"<b>{i}.</b> {rec}"))
    elements.append(Spacer(1, 8))

    # ── Methodology note ──────────────────────────────────────────────
    elements.append(H2("5. METHODOLOGY & LIMITATIONS"))
    elements.append(Body(
        "This report was generated automatically by EarthSense AI using "
        "Sentinel-2 Level-2A satellite imagery (10m spatial resolution) "
        "acquired via the Copernicus Data Space Ecosystem (ESA). "
        "Land cover classification performed by ResNet-50 CNN fine-tuned "
        "on EuroSAT dataset (97.78% validation accuracy). "
        "Civilian infrastructure data sourced from OpenStreetMap via "
        "Overpass API."
    ))
    elements.append(H2("KNOWN LIMITATIONS"))
    elements.append(Body(
        "Disaster-type classification (flood/fire/earthquake/cyclone) was "
        "evaluated and found to exhibit a train/test domain mismatch: the "
        "underlying model was trained on ground-level disaster photography "
        "and does not generalize to top-down satellite imagery. This "
        "component has been disabled. The Civilian Risk Score in this report "
        "is derived from land cover classification and civilian infrastructure "
        "proximity only. Future work includes retraining on satellite-specific "
        "damage datasets (e.g. xBD/xView2)."
    ))
    elements.append(Note(
        "DISCLAIMER: This is a preliminary automated assessment and has "
        "not been validated in the field. Damage estimates are approximate "
        "and based on AI analysis of satellite imagery. Ground-truth "
        "verification is required before operational decisions are made. "
        "This report is classified FOR OFFICIAL USE ONLY."
    ))
    elements.append(Spacer(1, 8))

    # ── Footer ────────────────────────────────────────────────────────
    elements.append(HRFlowable(width="100%", thickness=2, color=UN_BLUE))
    footer_data = [[
        Paragraph(
            f"<b>EarthSense AI</b> · AIML Group 46 · Parul University · "
            f"Vadodara, India",
            ParagraphStyle("fl", fontSize=7, textColor=colors.HexColor("#616161"))
        ),
        Paragraph(
            f"Report ID: {report_id} · {ts}",
            ParagraphStyle("fr", fontSize=7, textColor=colors.HexColor("#616161"),
                           alignment=2)
        )
    ]]
    footer_table = Table(footer_data, colWidths=[10*cm, 8*cm])
    footer_table.setStyle(TableStyle([
        ("TOPPADDING",   (0,0), (-1,-1), 4),
        ("BOTTOMPADDING",(0,0), (-1,-1), 0),
    ]))
    elements.append(footer_table)

    doc.build(elements)
    buf.seek(0)
    return buf.read()


def _distance_risk(dist_km: float) -> str:
    if dist_km <= 1:   return "CRITICAL"
    if dist_km <= 5:   return "HIGH"
    if dist_km <= 10:  return "MODERATE"
    if dist_km <= 20:  return "LOW"
    return "MINIMAL"


def _get_recommendations(
    risk_score: float,
    is_disaster: bool,
    hospital_count: int,
    land_cover: str
) -> list:
    recs = []
    if risk_score >= 75:
        recs.append(
            "IMMEDIATE ACTION REQUIRED: Deploy humanitarian response teams "
            "to the affected area. Coordinate with UN OCHA and local "
            "emergency services without delay."
        )
        recs.append(
            "Establish safe evacuation corridors for civilians, prioritising "
            "hospital patients, children, and elderly populations."
        )
    if is_disaster:
        recs.append(
            "Disaster activity confirmed by satellite analysis. Activate "
            "emergency response protocols. Aerial and ground assessment "
            "teams should be deployed within 24 hours."
        )
    if hospital_count > 0:
        recs.append(
            f"{hospital_count} hospital(s) identified within the analysis "
            "radius. Medical supply chains must be verified operational. "
            "Coordinate medical evacuation planning with facility administrators."
        )
    if land_cover in ["Industrial", "Residential"]:
        recs.append(
            "Urban or industrial land cover detected. Risk of secondary "
            "hazards including chemical spills, structural collapse, and "
            "unexploded ordnance. Specialised assessment teams recommended."
        )
    recs.append(
        "Continue satellite monitoring at 5-day intervals (Sentinel-2 "
        "revisit cycle) to track changes in damage extent and civilian "
        "infrastructure status."
    )
    recs.append(
        "Share this assessment with relevant UN agencies (OCHA, UNHCR, "
        "UNICEF), NGO partners, and national emergency management authorities "
        "for coordinated humanitarian response planning."
    )
    return recs


# ── API endpoints ─────────────────────────────────────────────────────

@router.post("/civilian-protection")
async def generate_civilian_report(payload: dict):
    """
    Generates UNOSAT-style civilian protection PDF report.
    Called automatically when risk score >= 75.
    Also callable manually for any completed analysis.
    """
    try:
        protection_result = payload.get("protection_result", {})
        satellite_b64     = payload.get("satellite_image_base64", None)
        pdf_bytes = build_unosat_style_pdf(protection_result, satellite_b64)
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition":
                     f"attachment; filename=EarthSense_CivProtection_{ts}.pdf"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate")
async def generate_standard_report(payload: dict):
    """
    Standard satellite analysis report for Phase 1.
    """
    result   = payload.get("result", {})
    filename = payload.get("filename", "unknown")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=2*cm, rightMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    styles   = getSampleStyleSheet()
    elements = []
    ts = datetime.utcnow().strftime("%d %B %Y, %H:%M UTC")

    lulc     = result.get("lulc", {})
    disaster = result.get("disaster", {})
    ndvi     = result.get("ndvi", {})
    health   = result.get("health_score", {})

    def H(text, size=14):
        return Paragraph(text, ParagraphStyle(
            "H", fontSize=size, textColor=UN_DARK,
            fontName="Helvetica-Bold", spaceAfter=6, spaceBefore=10
        ))
    def B(text):
        return Paragraph(text, ParagraphStyle(
            "B", fontSize=9, leading=14, spaceAfter=4
        ))

    # Header
    hdr = Table([[
        Paragraph("<b>EARTHSENSE AI</b><br/><font size='9'>"
                  "SATELLITE ANALYSIS REPORT</font>",
                  ParagraphStyle("t", fontSize=15, textColor=colors.white,
                                 fontName="Helvetica-Bold", leading=20)),
        Paragraph(f"<b>Generated:</b> {ts}<br/><b>File:</b> {filename}",
                  ParagraphStyle("s", fontSize=8, textColor=colors.white,
                                 leading=14))
    ]], colWidths=[10*cm, 8*cm])
    hdr.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (-1,-1), UN_DARK),
        ("TOPPADDING",   (0,0), (-1,-1), 12),
        ("BOTTOMPADDING",(0,0), (-1,-1), 12),
        ("LEFTPADDING",  (0,0), (-1,-1), 12),
    ]))
    elements.append(hdr)
    elements.append(Spacer(1, 10))
    elements.append(H("ANALYSIS SUMMARY"))

    # Score box
    score_color = colors.HexColor(health.get("grade_color", "#1d4ed8"))
    summary = Table([[
        Paragraph(f"<font size='38' color='#{score_color.hexval()[2:]}'>"
                  f"<b>{health.get('total_score','—')}</b></font><br/>"
                  f"<font size='9'>HEALTH SCORE</font>",
                  ParagraphStyle("sc", alignment=1)),
        Paragraph(
            f"<b>Grade:</b> {health.get('grade','—')} — "
            f"{health.get('grade_label','—')}<br/>"
            f"<b>Land Cover:</b> {lulc.get('predicted_class','—')} "
            f"({lulc.get('confidence',0):.1f}%)<br/>"
            f"<b>Disaster:</b> {disaster.get('predicted_class','—')} "
            f"({'ALERT' if disaster.get('alert_required') else 'CLEAR'})<br/>"
            f"<b>NDVI:</b> {ndvi.get('mean_ndvi',0):.4f} — "
            f"{ndvi.get('health_status','—')}<br/>"
            f"<b>Recommendation:</b> {health.get('recommendation','—')[:100]}...",
            ParagraphStyle("det", fontSize=9, leading=14)
        )
    ]], colWidths=[4.5*cm, 13.5*cm])
    summary.setStyle(TableStyle([
        ("BOX",          (0,0), (-1,-1), 0.5, BORDER_GRAY),
        ("INNERGRID",    (0,0), (-1,-1), 0.5, BORDER_GRAY),
        ("BACKGROUND",   (0,0), (0,0), LIGHT_GRAY),
        ("TOPPADDING",   (0,0), (-1,-1), 10),
        ("BOTTOMPADDING",(0,0), (-1,-1), 10),
        ("LEFTPADDING",  (0,0), (-1,-1), 10),
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
        ("ALIGN",        (0,0), (0,0), "CENTER"),
    ]))
    elements.append(summary)
    elements.append(Spacer(1, 12))
    elements.append(H("CLASSIFICATION DETAILS", 11))

    rows = [["MODULE", "RESULT", "CONFIDENCE", "MODEL"]]
    for mod, res, conf, mdl in [
        ("LULC Classification",
         lulc.get("predicted_class","—"),
         f"{lulc.get('confidence',0):.1f}%",
         "ResNet-50 · EuroSAT"),
        ("Disaster Detection",
         disaster.get("predicted_class","—").upper(),
         f"{disaster.get('confidence',0):.1f}%",
         "EfficientNet-B4 · AIDER"),
        ("Vegetation (NDVI)",
         ndvi.get("health_status","—"),
         f"{ndvi.get('mean_ndvi',0):.4f}",
         "Spectral formula"),
    ]:
        rows.append([mod, res, conf, mdl])
    tbl = Table(rows, colWidths=[5*cm, 4*cm, 3*cm, 6*cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (-1,0), UN_DARK),
        ("TEXTCOLOR",    (0,0), (-1,0), colors.white),
        ("FONTNAME",     (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",     (0,0), (-1,-1), 9),
        ("GRID",         (0,0), (-1,-1), 0.5, BORDER_GRAY),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white, LIGHT_GRAY]),
        ("TOPPADDING",   (0,0), (-1,-1), 6),
        ("BOTTOMPADDING",(0,0), (-1,-1), 6),
        ("LEFTPADDING",  (0,0), (-1,-1), 8),
    ]))
    elements.append(tbl)
    elements.append(Spacer(1, 8))
    elements.append(HRFlowable(width="100%", thickness=1, color=UN_BLUE))
    elements.append(Paragraph(
        f"EarthSense AI · AIML 46 · Parul University · {ts} · "
        "FOR OFFICIAL USE ONLY",
        ParagraphStyle("ft", fontSize=7, alignment=1,
                       textColor=colors.HexColor("#9e9e9e"), spaceBefore=4)
    ))
    doc.build(elements)
    buf.seek(0)
    return StreamingResponse(
        io.BytesIO(buf.read()),
        media_type="application/pdf",
        headers={"Content-Disposition":
                 f"attachment; filename=EarthSense_Analysis_{int(datetime.utcnow().timestamp())}.pdf"}
    )


@router.post("/send-defense")
async def send_to_defense(payload: dict):
    result   = payload.get("result", {})
    filename = payload.get("filename", "unknown")
    api_key  = os.getenv("SENDGRID_API_KEY", "")
    military = os.getenv("MILITARY_EMAIL", "")

    if not api_key or "your-sendgrid" in api_key:
        return {"sent": False,
                "message": "Add SENDGRID_API_KEY and MILITARY_EMAIL to .env"}

    # Build PDF
    buf = io.BytesIO()
    # Reuse standard report
    res = await generate_standard_report({"result": result, "filename": filename})
    pdf_content = b""
    async for chunk in res.body_iterator:
        pdf_content += chunk
    b64_pdf = base64.b64encode(pdf_content).decode()

    ts    = datetime.utcnow().strftime("%d %B %Y %H:%M UTC")
    score = result.get("health_score", {}).get("total_score", "—")
    lulc  = result.get("lulc", {}).get("predicted_class", "—")
    alert = result.get("disaster", {}).get("alert_required", False)

    try:
        r = requests.post(
            "https://api.sendgrid.com/v3/mail/send",
            headers={"Authorization": f"Bearer {api_key}",
                     "Content-Type": "application/json"},
            json={
                "personalizations": [{
                    "to": [{"email": military}],
                    "subject": f"[EarthSense AI] Satellite Analysis — "
                               f"Score {score}/100 — {ts}"
                }],
                "from": {
                    "email": os.getenv("ALERT_FROM_EMAIL",
                                       "alerts@earthsense.ai")
                },
                "content": [{
                    "type": "text/plain",
                    "value": (
                        f"EarthSense AI — Satellite Analysis Report\n"
                        f"Generated: {ts}\nFile: {filename}\n"
                        f"Health Score: {score}/100\nLand Cover: {lulc}\n"
                        f"Alert: {'YES' if alert else 'NO'}\n\n"
                        f"Full PDF attached."
                    )
                }],
                "attachments": [{
                    "content":  b64_pdf,
                    "type":     "application/pdf",
                    "filename": f"EarthSense_{int(datetime.utcnow().timestamp())}.pdf"
                }]
            },
            timeout=15
        )
        return {"sent": r.status_code == 202}
    except Exception as e:
        return {"sent": False, "error": str(e)}