# sources/phc_pdf.py

import requests
import camelot
import tempfile


def load_phc_pdf(pdf_url):

    r = requests.get(pdf_url, timeout=120)
    r.raise_for_status()

    tmp = tempfile.NamedTemporaryFile(
        suffix=".pdf",
        delete=False
    )

    tmp.write(r.content)
    tmp.close()

    tables = camelot.read_pdf(
        tmp.name,
        pages="all",
        flavor="stream"
    )

    meta = {
        "resource_name": "PHC HIV/AIDS statistics",
        "resource_url": pdf_url,
        "resource_format": "pdf",
        "dataset_id": "phc_hiv_pdf"
    }

    return tables, meta