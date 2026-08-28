import os
import requests
from datetime import datetime


def send_risk_alert(
    risk_score:    float,
    risk_level:    str,
    coordinates:   dict,
    lulc_class:    str,
    disaster_type: str,
    infrastructure: dict,
    proximity:     dict
) -> dict:
    """
    Sends automatic alert when civilian risk score >= 75.
    Uses SendGrid API to email military dashboard
    and NGO contact simultaneously.
    """
    api_key    = os.getenv("SENDGRID_API_KEY", "")
    from_email = os.getenv("ALERT_FROM_EMAIL", "alerts@earthsense.ai")
    to_emails  = [
        os.getenv("MILITARY_EMAIL",  "military-dashboard@example.com"),
        os.getenv("NGO_EMAIL",       "ngo-coordinator@example.com"),
    ]

    timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    lat = coordinates.get("lat", "N/A")
    lon = coordinates.get("lon", "N/A")

    subject = (f"[EARTHSENSE AI ALERT] {risk_level} Civilian Risk "
               f"Score {risk_score}/100 — {timestamp}")

    body = f"""
EARTHSENSE AI — AUTOMATED CIVILIAN PROTECTION ALERT
====================================================

RISK LEVEL    : {risk_level}
RISK SCORE    : {risk_score} / 100
TIMESTAMP     : {timestamp}
COORDINATES   : Lat {lat}, Lon {lon}

ANALYSIS RESULTS
----------------
Land Cover    : {lulc_class}
Disaster      : {disaster_type}

NEAREST CIVILIAN INFRASTRUCTURE
--------------------------------
Hospital      : {proximity['nearest_hospital']['name']} 
               ({proximity['nearest_hospital']['distance_km']} km away)
School        : {proximity['nearest_school']['name']}
               ({proximity['nearest_school']['distance_km']} km away)
Refugee Camp  : {proximity['nearest_refugee_camp']['name']}
               ({proximity['nearest_refugee_camp']['distance_km']} km away)

INFRASTRUCTURE IN AREA
-----------------------
Hospitals     : {len(infrastructure.get('hospitals', []))}
Schools       : {len(infrastructure.get('schools', []))}
Refugee Camps : {len(infrastructure.get('refugee_camps', []))}

RECOMMENDED ACTION
------------------
Civilian infrastructure is at {risk_level} risk.
Immediate review and response coordination required.

This is an automated alert from EarthSense AI satellite
monitoring system. Risk score threshold: 75/100.
====================================================
"""

    if not api_key or "your" in api_key.lower():
        # SendGrid not configured — log alert locally
        print(f"\n{'='*50}")
        print(f"ALERT WOULD BE SENT: {subject}")
        print(body)
        print(f"{'='*50}\n")
        return {
            "alert_sent":  False,
            "reason":      "SendGrid API key not configured",
            "alert_logged": True,
            "subject":     subject
        }

    # Send via SendGrid API
    payload = {
        "personalizations": [
            {
                "to": [{"email": e} for e in to_emails],
                "subject": subject
            }
        ],
        "from":    {"email": from_email},
        "content": [{"type": "text/plain", "value": body}]
    }

    try:
        response = requests.post(
            "https://api.sendgrid.com/v3/mail/send",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type":  "application/json"
            },
            json=payload,
            timeout=10
        )
        sent = response.status_code == 202
        return {
            "alert_sent":  sent,
            "status_code": response.status_code,
            "recipients":  to_emails,
            "subject":     subject
        }
    except Exception as e:
        return {
            "alert_sent": False,
            "error":      str(e),
            "subject":    subject
        }