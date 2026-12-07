from sources.phc.phc_pdf import load_phc_pdf
from sources.phc.transform_phc import transform_phc_hiv
from bd.etl import load_data_to_db

pdf_url = "https://phc.org.ua/sites/default/files/users/user165/%D0%BE%D0%BF%D0%B5%D1%80%D0%B0%D1%82%D0%B8%D0%B2%D0%BD%D0%B0%20%D1%96%D0%BD%D1%84%D0%BE-09.11.2026%D1%81%D0%B0%D0%B9%D1%82.pdf"
# pdf_url = ""

tables, meta = load_phc_pdf(pdf_url)

print("TABLES FOUND:", len(tables))

for i, table in enumerate(tables):
    print(f"\n===== TABLE {i} =====")
    print(table.df.head())

df = transform_phc_hiv(
    tables,
    period_start="2026-10-01",
    meta=meta
)

print(df.head())

load_data_to_db(
    df,
       source_name=meta["resource_name"],
    source_url=meta["resource_url"],
    source_description=meta["dataset_id"],
    source_format=meta["resource_format"]
)