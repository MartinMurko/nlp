import pandas as pd
import ftfy
import unicodedata
import re

def main():
    tales=pd.read_csv("data/raw/aft.csv",dtype=str,keep_default_na=False)
    types=pd.read_csv("data/raw/atu_df.csv",dtype=str,keep_default_na=False)
    tales["tale_id"]=range(len(tales))
    tales=tales.merge(types[["atu_id","chapter","division","tale_name"]],on="atu_id",how="left")
    tales["text_clean"]=tales["text"].apply(clean)
    tales["word_count"]=tales["text_clean"].str.split().str.len()
    //tales=tales[tales["word_count"]>=150]
    tales=dedupe(tales)
    tales=delete_non_stories(tales)
    tales=tales.drop(columns=["temp","length","notes","source","data_source","date_obtained","text"])
    tales=tales.rename(columns={"text_clean":"text","tale_name":"tale_type"})
    tales.to_parquet("data/processed/tales.parquet", index=False)

def clean(text:str):
    text=fix_symbols(text)
    text=remove_translator_notes(text)
    text=cut_citations(text)
    text=remove_morals(text)
    text=normalize_whitespaces(text)
    return text

def fix_symbols(text:str):
    text=ftfy.fix_text(text)
    text=unicodedata.normalize("NFKC",text)
    text=text.replace("\xad","")
    text=text.replace("\ufffd","")
    return text

def normalize_whitespaces(text:str):
    text=" ".join(text.split())
    return text

def remove_translator_notes(text:str):
    text=re.sub(r'\[.*?\]',' ',text)
    return text

CITATIONS="|".join([
        r"\([A-Z][\w ,.]*:",
        r"\bpp?\. [0-9]+",
        r"no\. [0-9]+",
        r"vol\. [0-9]+",
        r"\(\d{4}\)",
        r"translated by",
        r"edited by",
        r"Return to D. L. Ashliman",
        r"Notes? by ",
        r"Sources?:",
        r"Notes?:",
        r"Hausmärchen",
        r"\'s note",
        r"\'s source",
    ])

def cut_citations(text:str):
    start=int(len(text)*0.7)
    m=re.search(CITATIONS,text[start:])
    if (m):
        text=text[:start+m.start()]
    return text

def remove_morals(text:str):
    moral=re.search(r"[.!?]\s+(the\s+)?moral",text,flags=re.IGNORECASE)
    if(moral):
        text=text[:moral.start()+1]
    return text

def dedupe(tales:pd.DataFrame)->pd.DataFrame:
    tales["length"] = tales["text_clean"].str.len()
    tales["temp"]=tales["text_clean"].str.lower().str.replace(r"[^a-z]", "", regex=True).str[:150]
    tales=tales.sort_values("length",ascending=False)
    tales = tales.drop_duplicates(subset=["temp", "atu_id"], keep="first")
    tales=tales.sort_index()
    return tales

non_story_list=["Type 510B tales in the English Language (English)","The Travelling Scholar from Paradise"]

def delete_non_stories(tales:pd.DataFrame)->pd.DataFrame:
    tales=tales[~tales["tale_title"].isin(non_story_list)]
    return tales

    
if __name__=="__main__":
    main()