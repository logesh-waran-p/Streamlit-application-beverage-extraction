import streamlit as st
import pandas as pd
import re
from rapidfuzz import fuzz
from io import BytesIO

KEYWORDS = [
    "water", "wtr", "aqua", "agua", "h2o", "spring", "mineral", "purified", "distilled",
    "alkaline", "sparkling", "carbonated", "club soda", "seltzer", "tonic water",
    "smartwater", "fiji", "dasani", "evian", "zephyrhills", "perrier", "san pellegrino",
    "nestle", "voss", "eternal", "ice mountain", "poland spring", "arrowhead", "aquafina", "soft", "drink",
    "juice", "jce", "jc", "oj", "nectar", "smoothie", "fruit punch", "punch", "cranberry", "lime",
    "coconut water", "lychee",
    "tea", "iced tea", "matcha", "chai", "yerba", "yerba mate", "green tea", "black tea",
    "white tea", "oolong", "herbal tea", "milk tea", "thai tea", "bubble tea", "boba",
    "lemonade", "lem", "lmnd", "citrus", "limeade", "orangeade", "ade",
    "coffee", "iced coffee", "cold brew", "latte", "espresso", "americano", "mocha",
    "cappuccino", "frappuccino", "macchiato", "nitro cold brew", "milo", "hot cocoa",
    "chocolate drink", "protein shake", "energy shake",
    "soda", "cola", "coke", "coca-cola", "pepsi", "fanta", "crush", "root beer",
    "ginger ale", "sprite", "7up", "mountain dew", "dr pepper", "cream soda",
    "diet coke", "diet pepsi", "rc cola", "big red", "ale 8", "squirt", "sun drop",
    "canada dry", "sierra mist",
    "gatorade", "gatorlyte", "powerade", "propel", "prime", "bodyarmor", "electrolit",
    "vitaminwater", "hydration", "energy water",
    "monster", "rockstar", "bang", "ghost", "yerba mate", "red bull", "5-hour energy",
    "nos", "amp", "xs energy", "c4", "reign", "guru", "celcius",
    "kombucha", "kmcha", "chicha", "fermented tea", "sparkling tea", "mate",
    "alkaline water", "flavored water", "coconut water",
    "beer", "lager", "ale", "stout", "cider", "wine", "vodka", "whiskey", "rum",
    "gin", "tequila", "champagne", "seltzer", "hard seltzer", "cider",
    "oz", "ounce", "ounces", "fl oz", "fluid ounce",
    "liter", "lit", "ltr", "l", "ml", "milliliter", "centiliter", "cl",
    "gallon", "gal", "quart", "qt", "pint", "pt", "half pint", "fifth",
    "pack", "pk", "bottle", "can", "jar", "carton", "tetra pak", "box",
    "cup", "mug", "jug", "keg", "growler", "pouch", "tetrapack", "tetra",
    "6-pack", "12-pack", "24-pack", "case", "single serve", "multi-pack",
    "bundle", "value pack", "family pack"
]
KEYWORDS = list(dict.fromkeys([k.strip() for k in KEYWORDS]))

def normalize_text(s: str) -> str:
    if pd.isna(s):
        return ""
    s = str(s).lower()
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def keyword_present_in_text(text: str, keyword: str, fuzzy_threshold: int = 88) -> bool:
    if not text:
        return False
    txt = normalize_text(text)
    kw = keyword.lower().strip()
    if len(kw) <= 3:
        if re.search(r"\b" + re.escape(kw) + r"\b", txt):
            return True
    else:
        if kw in txt:
            return True
        if re.search(r"\b" + re.escape(kw) + r"\b", txt):
            return True
    if fuzz.partial_ratio(kw, txt) >= fuzzy_threshold:
        return True
    if fuzz.token_set_ratio(kw, txt) >= fuzzy_threshold:
        return True
    return False

def process_file(df, key_col, desc_col, fuzzy_threshold):
    # Ensure we preserve original order and pairing
    keys = df[key_col].fillna("").astype(str).tolist()
    descriptions = df[desc_col].fillna("").astype(str).tolist()

    match_results = []
    for text in descriptions:
        matched = []
        for kw in KEYWORDS:
            if keyword_present_in_text(text, kw, fuzzy_threshold=fuzzy_threshold):
                matched.append(kw)
        if matched:
            # preserve insertion order and unique
            unique_matched = list(dict.fromkeys(matched))
            match_results.append(", ".join(unique_matched))
        else:
            match_results.append("not match")

    df_out = pd.DataFrame({
        key_col: keys,
        desc_col: descriptions,
        "match description": match_results
    })
    return df_out

st.title("🔎 Beverage Keyword Matcher (with External Code)")

uploaded_file = st.file_uploader("Upload your Excel file", type=["xlsx"])
desc_col = st.text_input("Enter the column name containing descriptions:", "Description")
key_col = st.text_input("Enter the column name that is the unique key:", "External Code")
fuzzy_threshold = st.slider("Select fuzzy threshold", 50, 100, 88)

if uploaded_file:
    try:
        df_in = pd.read_excel(uploaded_file, engine="openpyxl")
    except Exception as e:
        st.error(f"Failed to read the uploaded file: {e}")
        st.stop()

    st.write("Preview of uploaded file:")
    st.dataframe(df_in.head())

    # Check for required columns
    missing_cols = [c for c in (key_col, desc_col) if c not in df_in.columns]
    if missing_cols:
        st.error(f"Column(s) {missing_cols} not found. Available columns: {df_in.columns.tolist()}")
    else:
        if st.button("Run Keyword Matching"):
            df_out = process_file(df_in, key_col, desc_col, fuzzy_threshold)
            st.success(f"Processed {len(df_out)} rows.")
            st.write("Preview of output (first rows):")
            st.dataframe(df_out.head())

            output = BytesIO()
            df_out.to_excel(output, index=False, engine="openpyxl")
            output.seek(0)
            st.download_button(
                label="📥 Download Result as Excel",
                data=output,
                file_name="output_with_keywords.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
