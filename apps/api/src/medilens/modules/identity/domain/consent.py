"""Purpose-based consents (BR-002; Law 91/2025/QH15 explicit consent for health data).
Types match regulatory/legal/consent.md C1-C4."""

from typing import Literal

ConsentType = Literal[
    "health_data_processing", "ai_processing_overseas", "data_donation", "product_analytics"
]
