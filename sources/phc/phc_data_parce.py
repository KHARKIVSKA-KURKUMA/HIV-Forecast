from sources.phc.phc_pdf import load_phc_pdf
from sources.phc.transform_phc import transform_phc_hiv
from bd.etl import load_data_to_db

pdf_url = "https://phc.org.ua/sites/default/files/users/user161/hiv_aids_statistics_operinfo_2026.01.pdf"

tables, meta = load_phc_pdf(pdf_url)

print("TABLES FOUND:", len(tables))

for i, table in enumerate(tables):
    print(f"\n===== TABLE {i} =====")
    print(table.df.head())

df = transform_phc_hiv(
    tables,
    period_start="2026-01-01",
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