"""Server-side share card generator.

Renders high-resolution SVG shareable community cards from sanitized aggregates only.
Privacy by design: Never includes personal household data, coordinates, or user names.
"""

from __future__ import annotations

import html

from app.llm.sanitize import sanitize_text


def generate_rwa_share_card_svg(
    community_name: str,
    habits: list[str],
    num_flats: int,
    co2_saved_kg: float,
) -> str:
    """Generate clean, publication-ready SVG card for WhatsApp and social sharing."""
    safe_name = html.escape(sanitize_text(community_name or "Our Society", max_len=45))
    safe_flats = max(1, min(1000, int(num_flats)))
    safe_co2 = max(0.0, float(co2_saved_kg))

    habit_labels = {
        "no_idling": "Zero Vehicle Idling at Gates",
        "school_carpool": "Shared School Carpooling",
        "zero_waste_burning": "Zero Waste / Leaf Burning",
    }
    habit_items = [html.escape(habit_labels.get(h, h)) for h in habits[:3]]

    items_svg = ""
    y_pos = 280
    for h in habit_items:
        items_svg += f"""
        <g transform="translate(60, {y_pos})">
            <circle cx="12" cy="12" r="10" fill="#16a34a" />
            <path d="M7 12l3 3 7-7" stroke="#ffffff" stroke-width="2.5" fill="none" stroke-linecap="round" stroke-linejoin="round" />
            <text x="36" y="17" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="16" font-weight="600" fill="#0f172a">{h}</text>
        </g>
        """
        y_pos += 45

    svg = f"""<svg width="800" height="500" viewBox="0 0 800 500" fill="none" xmlns="http://www.w3.org/2000/svg">
    <defs>
        <linearGradient id="bgGrad" x1="0" y1="0" x2="800" y2="500" gradientUnits="userSpaceOnUse">
            <stop stop-color="#f8fafc" />
            <stop offset="1" stop-color="#f1f5f9" />
        </linearGradient>
        <linearGradient id="cardGrad" x1="0" y1="0" x2="800" y2="0" gradientUnits="userSpaceOnUse">
            <stop stop-color="#15803d" />
            <stop offset="1" stop-color="#16a34a" />
        </linearGradient>
    </defs>

    <!-- Background -->
    <rect width="800" height="500" rx="32" fill="url(#bgGrad)" />
    <rect x="1" y="1" width="798" height="498" rx="31" stroke="#e2e8f0" stroke-width="2" />

    <!-- Top Banner -->
    <rect x="0" y="0" width="800" height="100" rx="32" fill="url(#cardGrad)" />
    <rect x="0" y="70" width="800" height="30" fill="url(#cardGrad)" />

    <text x="50" y="45" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="14" font-weight="700" fill="#bbf7d0" letter-spacing="1.5">BREATHEBETTER COMMUNITY ACTION</text>
    <text x="50" y="78" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="26" font-weight="900" fill="#ffffff">{safe_name}</text>

    <!-- Stat 1: Flats -->
    <g transform="translate(60, 135)">
        <rect width="320" height="105" rx="20" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5" />
        <text x="24" y="38" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="13" font-weight="700" fill="#64748b" text-transform="uppercase">Participating Households</text>
        <text x="24" y="82" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="38" font-weight="900" fill="#0f172a">{safe_flats}</text>
        <text x="110" y="78" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="16" font-weight="600" fill="#64748b">flats united</text>
    </g>

    <!-- Stat 2: CO2 Saved -->
    <g transform="translate(420, 135)">
        <rect width="320" height="105" rx="20" fill="#ffffff" stroke="#bbf7d0" stroke-width="1.5" />
        <text x="24" y="38" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="13" font-weight="700" fill="#15803d" text-transform="uppercase">Collective CO2 Prevented</text>
        <text x="24" y="82" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="38" font-weight="900" fill="#16a34a">~{safe_co2:.1f}</text>
        <text x="170" y="78" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="16" font-weight="600" fill="#15803d">kg / day</text>
    </g>

    <!-- Habits Checklist Title -->
    <text x="60" y="265" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="13" font-weight="800" fill="#475569" letter-spacing="1">COLLECTIVE WINTER SMOG HABITS ADOPTED:</text>

    <!-- Habit items -->
    {items_svg}

    <!-- Footer Note -->
    <g transform="translate(60, 440)">
        <text x="0" y="20" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif" font-size="12" font-weight="500" fill="#94a3b8">BreatheBetter Urban Air Assistant · Pure Science &amp; Transparent Math · Delhi Winter Smog Challenge</text>
    </g>
</svg>"""
    return svg
