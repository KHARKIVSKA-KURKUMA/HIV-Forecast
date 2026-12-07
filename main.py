from sources.gov.data_gov_ua import load_raw_data
from sources.gov.transform_gov import transform_hiv_regions
from bd.etl import load_data_to_db

raw_df, meta = load_raw_data()

clean_df = transform_hiv_regions(raw_df, meta)

print(clean_df.head())

load_data_to_db(
    clean_df,
    source_name=meta["resource_name"],
    source_url=meta["resource_url"],
    source_description=meta["dataset_id"],
    source_format=meta["resource_format"]
)