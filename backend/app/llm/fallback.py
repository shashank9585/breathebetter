"""Deterministic template fallback advice generator.

Used whenever the LLM fails, times out, violates the schema, or outputs ungrounded numbers.
Supports English ('en'), Hindi ('hi'), and Hinglish ('hinglish').
"""

from __future__ import annotations

from typing import Any

from app.llm.schemas import CoachingPlan, ScheduleBlock, SwapExplanation


def build_fallback_plan(
    engine_data: dict[str, Any],
    has_vulnerable: bool = False,
    language: str = "en",
) -> CoachingPlan:
    """Generate deterministic, 100% grounded advice based directly on engine output."""
    dose_central = engine_data.get("dose", {}).get("central_ug", 0.0)
    has_window = engine_data.get("ventilation", {}).get("has_window", False)
    vent_pm25 = engine_data.get("ventilation", {}).get("outdoor_pm25_ugm3", 0.0)

    # Medical / caution notice
    if has_vulnerable:
        caution_en = "Important: Children, seniors, or members with respiratory conditions should limit outdoor exposure and consult a qualified doctor regarding medication and care. This is not medical advice."
        caution_hi = "महत्वपूर्ण: बच्चों, बुजुर्गों या सांस की समस्या वाले सदस्यों को बाहर जाने से बचना चाहिए और योग्य डॉक्टर से सलाह लेनी चाहिए। यह चिकित्सा सलाह नहीं है।"
        caution_hinglish = "Important: Baccho, seniors aur asthma/respiratory condition wale members ko outdoor exposure avoid karna chahiye aur doctor se consult karein. Yeh medical advice nahi hai."
    else:
        caution_en = "Notice: Outdoor pollution levels are elevated today. This information is for planning purposes and does not constitute medical advice."
        caution_hi = "सूचना: आज बाहरी प्रदूषण का स्तर अधिक है। यह जानकारी केवल योजना के लिए है और चिकित्सा सलाह नहीं है।"
        caution_hinglish = "Notice: Aaj pollution levels high hain. Yeh routine planning purpose ke liye hai aur medical advice nahi hai."

    if language == "hi":
        summary = (
            f"आज आपके परिवार का अनुमानित श्वासित पीएम 2.5 डोज़ {round(dose_central):.0f} माइक्रोग्राम है।"
        )
        sched = [
            ScheduleBlock(
                time_block="सुबह 06:00 - 10:00",
                action="खिड़कियां बंद रखें और सुबह की बाहरी सैर या व्यायाम से बचें।",
                why="सुबह की तापमान विलोम (inversion) स्थिति के कारण सतह पर प्रदूषण सबसे अधिक होता है।",
            )
        ]
        if has_window:
            sched.append(
                ScheduleBlock(
                    time_block="दोपहर का वेंटिलेशन",
                    action=f"घर में सीमित समय के लिए खिड़की खोलें (अनुमानित पीएम 2.5: {round(vent_pm25):.0f} ug/m3)।",
                    why="दोपहर के समय हवा के संवहन और बेहतर मिश्रण से बाहर प्रदूषण स्तर अपेक्षाकृत कम है।",
                )
            )
        else:
            sched.append(
                ScheduleBlock(
                    time_block="पूरा दिन",
                    action="खिड़कियां पूरी तरह बंद रखें और इनडोर एयर प्यूरिफायर या सील का उपयोग करें।",
                    why="आज कोई सुरक्षित वेंटिलेशन विंडो उपलब्ध नहीं है।",
                )
            )

        tips = [
            "घर में झाड़ू लगाने की जगह गीला पोछा लगाएं ताकि धूल हवा में न उड़े।",
            "आज अगरबत्ती, धूप या कॉइल न जलाएं।",
            "रसोई में खाना बनाते समय एग्जॉस्ट पंखा चलाएं।",
        ]
        rwa = "आरडब्ल्यूए सूचना: कृपया आज रात और सुबह गेट पर वाहनों की आइडलिंग बंद रखें और सोसाइटी में कचरा जलाने पर शून्य सहनशीलता बनाए रखें।"
        caution = caution_hi

    elif language == "hinglish":
        summary = f"Aaj aapki family ka estimated inhaled PM2.5 dose {round(dose_central):.0f} micrograms hai."
        sched = [
            ScheduleBlock(
                time_block="Subah 06:00 - 10:00",
                action="Windows band rakhein aur morning outdoor walk ya workout avoid karein.",
                why="Winter temperature inversion ki wajah se subah ground-level PM2.5 sabse zyada rehta hai.",
            )
        ]
        if has_window:
            sched.append(
                ScheduleBlock(
                    time_block="Afternoon Window",
                    action=f"Ghar mein short time ke liye ventilation karein (forecast PM2.5: {round(vent_pm25):.0f} ug/m3).",
                    why="Afternoon solar heating se boundary layer upar uthti hai aur hawa saaf hoti hai.",
                )
            )
        else:
            sched.append(
                ScheduleBlock(
                    time_block="Full Day",
                    action="Khidkiyan band rakhein; indoor air clean karne ke liye filtration use karein.",
                    why="Aaj koi safe ventilation window nahi hai, outdoor pollution continuously high hai.",
                )
            )

        tips = [
            "Dry sweeping ki jagah damp mopping (geela pocha) use karein dust suppress karne ke liye.",
            "Agarbatti, dhoop ya mosquito coils band rakhein severe pollution days par.",
            "Cooking/tadka ke time kitchen exhaust zaroor on rakhein.",
        ]
        rwa = "RWA Appeal: Society gate par vehicles ki idling avoid karein aur society premises mein waste burning bilkul na hone dein."
        caution = caution_hinglish

    else:  # en (default)
        summary = f"Today's estimated household inhaled PM2.5 dose is approximately {round(dose_central):.0f} µg."
        sched = [
            ScheduleBlock(
                time_block="06:00 - 10:00 Morning",
                action="Keep windows sealed and avoid outdoor runs or vigorous exercise.",
                why="Winter thermal inversion traps surface pollution at peak levels during morning hours.",
            )
        ]
        if has_window:
            sched.append(
                ScheduleBlock(
                    time_block="Afternoon Ventilation",
                    action=f"Open windows briefly for air exchange (forecast outdoor PM2.5: {round(vent_pm25):.0f} µg/m³).",
                    why="Higher solar radiation elevates the atmospheric boundary layer, dispersing local contaminants.",
                )
            )
        else:
            sched.append(
                ScheduleBlock(
                    time_block="All Day",
                    action="Keep windows closed; rely on mechanical filtration or a sealed clean room.",
                    why="No safe ventilation window detected: outdoor PM2.5 exceeds indoor thresholds throughout the day.",
                )
            )

        tips = [
            "Damp mop hard floors instead of dry sweeping to prevent particulate resuspension.",
            "Avoid burning incense, agarbatti, or scented candles indoors on severe air quality days.",
            "Operate kitchen exhaust or chimney with a dedicated door closed when frying or preparing tadka.",
        ]
        rwa = "RWA Notice: Please instruct security gates to turn off vehicle idling and observe strict zero-tolerance for open waste or leaf burning."
        caution = caution_en

    # Swap explanations from engine
    swaps_list: list[SwapExplanation] = []
    swaps_raw = engine_data.get("swaps", [])
    for s in swaps_raw:
        swaps_list.append(
            SwapExplanation(
                swap_name=s.get("swap_type", "Routine Swap"),
                exposure_impact=f"Personal exposure delta: {round(s.get('exposure_delta_central_ug', 0.0)):.0f} µg",
                emissions_impact=f"CO2 reduction: {round(abs(s.get('co2_delta_central_kg', 0.0)), 2):.2f} kg CO2",
                divergence_note=s.get("description"),
            )
        )

    return CoachingPlan(
        summary=summary,
        schedule=sched,
        indoor_tips=tips,
        swap_explanations=swaps_list,
        caution_note=caution,
        rwa_message=rwa,
    )
