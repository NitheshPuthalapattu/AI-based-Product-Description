# EXAMPLES — Common Use Cases

---

## 1. English product descriptions (default)

```python
# generate_descriptions.py config:
INPUT_FILE = "Input_File.xlsx"
TRANSLATION_LANGUAGE = None   # English
TONE = "formal"
MAX_TOKENS = 350
```

**Input row:**
| name | features | audience |
|------|----------|----------|
| Smartphone X200 | 6.5-inch OLED, 108MP camera, 5G | photography enthusiasts |

**Output:**
> The Smartphone X200 is the ultimate companion for photography enthusiasts who demand the very best. Its stunning 6.5-inch OLED display brings every image to life with vivid colour and razor-sharp detail, while the 108MP camera system captures professional-grade photos in any lighting condition. Stay connected at lightning speed with integrated 5G — because your creativity should never be slowed down. Elevate your mobile photography today with the Smartphone X200.

---

## 2. Dutch descriptions

```python
TRANSLATION_LANGUAGE = "Dutch"
TONE = "formal"
```

**Output:**
> De Smartphone X200 is de ultieme metgezel voor fotografieliefhebbers die het allerbeste eisen. Met het verbluffende 6,5-inch OLED-scherm komen alle beelden tot leven in levendige kleuren en scherpe details, terwijl de 108MP-camera professionele foto's maakt onder alle lichtomstandigheden. Ontdek de toekomst van mobiele fotografie met de Smartphone X200.

---

## 3. Casual English tone

```python
TRANSLATION_LANGUAGE = None
TONE = "casual"
```

**Output:**
> Meet the Smartphone X200 — your new favourite camera that happens to be a phone. Snap jaw-dropping shots with the 108MP lens, scroll through them on the gorgeous 6.5-inch OLED screen, and share everything instantly over 5G. Whether you're chasing golden hour or capturing everyday moments, the X200 has got you covered.

---

## 4. Large batch with checkpointing

For 1000+ products, the script auto-saves every 10 products:

```python
BATCH_SIZE = 10        # Save checkpoint every 10 products
SEMAPHORE_LIMIT = 5    # 5 concurrent API calls
```

If the run is interrupted, checkpoint files like `Output_Descriptions_checkpoint_100.xlsx` will be in your folder. You can resume by filtering out already-processed rows.

---

## 5. Quality filtering after generation

```python
import pandas as pd

df = pd.read_excel("Output_Descriptions.xlsx")

# Split by status
ready   = df[df["status"] == "ok"]
review  = df[df["status"] != "ok"]
errors  = df[df["status"] == "error"]

# Save separately
ready.to_excel("ready_to_publish.xlsx", index=False)
review.to_excel("manual_review.xlsx", index=False)

print(f"Ready: {len(ready)}, Review: {len(review)}, Errors: {len(errors)}")
```

---

## 6. Adding blocked words

```python
BLOCKED_WORDS = ["discount", "sale", "limited offer", "click here", "cheap"]
```

Any description containing these words will be flagged with status `review_needed` and the flag `blocked_words:sale` etc.

---

## 7. Enforcing character limits

```python
MAX_CHAR_LIMIT = 500  # Good for product listing pages with strict limits
MIN_CHAR_LIMIT = 150  # Ensure descriptions aren't too thin
```

Violations appear in the `quality_flags` column.
