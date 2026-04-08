"""
create_sample_input.py — creates a sample Input_File.xlsx for testing
Run once: python create_sample_input.py
"""
import pandas as pd

data = {
    "name": [
        "Smartphone X200",
        "Wireless Noise-Cancelling Headphones Pro",
        "Ultralight Hiking Backpack 45L",
        "Smart Home Security Camera",
        "Ergonomic Office Chair",
    ],
    "features": [
        "6.5-inch OLED display, 108MP triple camera, 5G, 128GB storage, 5000mAh battery",
        "40hr battery life, ANC, Bluetooth 5.2, foldable design, premium audio drivers",
        "45L capacity, waterproof ripstop nylon, aluminium frame, 1.2kg, chest strap",
        "4K resolution, night vision, two-way audio, IP66 weatherproof, AI motion detection",
        "Lumbar support, adjustable armrests, mesh back, 360 swivel, 5-year warranty",
    ],
    "audience": [
        "photography enthusiasts and tech-savvy professionals",
        "frequent travellers and remote workers",
        "outdoor adventurers and weekend hikers",
        "homeowners and families prioritising safety",
        "office workers and remote work professionals",
    ],
}

df = pd.DataFrame(data)
df.to_excel("Input_File.xlsx", index=False)
print(f"✅ Created Input_File.xlsx with {len(df)} sample products")
print("   Now run: python generate_descriptions.py")
