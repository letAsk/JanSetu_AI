class DepartmentMapper:
    def __init__(self):
        self.mapping = {
            # ── Road / Infrastructure ──────────────────────────────────────────
            "Road": "Road",
            "Roads": "Road",
            "Pothole": "Road",
            "Potholes": "Road",
            "Bridge": "Road",
            "Footpath": "Road",
            "Pavement": "Road",
            "Street": "Road",
            "Traffic": "Road",
            "Construction": "Road",
            "Building": "Road",
            "Infrastructure": "Road",
            "Encroachment": "Road",

            # ── Water ─────────────────────────────────────────────────────────
            "Water": "Water",
            "Leakage": "Water",
            "Sewage": "Water",
            "Drainage": "Water",
            "Drain": "Water",
            "Flood": "Water",
            "Pipeline": "Water",
            "Pipe": "Water",
            "Supply": "Water",
            "Tank": "Water",
            "Borewell": "Water",
            "Sewer": "Water",

            # ── Electricity ───────────────────────────────────────────────────
            "Electricity": "Electricity",
            "Street Light": "Electricity",
            "Streetlight": "Electricity",
            "Street Lights": "Electricity",
            "Power": "Electricity",
            "Wire": "Electricity",
            "Transformer": "Electricity",
            "Electric": "Electricity",
            "Lighting": "Electricity",
            "Outage": "Electricity",
            "Light": "Electricity",

            # ── Sanitation ────────────────────────────────────────────────────
            "Sanitation": "Sanitation",
            "Garbage": "Sanitation",
            "Waste": "Sanitation",
            "Trash": "Sanitation",
            "Dustbin": "Sanitation",
            "Litter": "Sanitation",
            "Cleanliness": "Sanitation",
            "Toilet": "Sanitation",
            "Sewerage": "Sanitation",
            "Dump": "Sanitation",
            "Manhole": "Sanitation",
            "Parks": "Sanitation",
            "Park": "Sanitation",
            "Garden": "Sanitation",

            # ── General / fallback → Road (most common department) ───────────
            "General": "Road",
            "Other": "Road",
            "Noise": "Sanitation",
            "Animal": "Sanitation",
        }

    def map_complaint(self, category):
        """
        Maps a complaint category to a specific government department.
        Tries exact match first, then case-insensitive partial match,
        then defaults to Road (largest department with most workers).
        """
        # 1. Exact match
        if category in self.mapping:
            return self.mapping[category]

        # 2. Case-insensitive exact match
        cat_lower = category.lower()
        for key, dept in self.mapping.items():
            if key.lower() == cat_lower:
                return dept

        # 3. Partial / keyword match (category contains a known keyword)
        for key, dept in self.mapping.items():
            if key.lower() in cat_lower or cat_lower in key.lower():
                return dept

        # 4. Final fallback: Road (never 'General Administration' which has no workers)
        print(f"[DEPT_MAPPER] Unknown category '{category}', defaulting to Road")
        return "Road"

department_mapper = DepartmentMapper()
