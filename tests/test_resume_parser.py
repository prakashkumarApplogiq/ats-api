"""Tests for resume text parsing heuristics."""

from app.features.candidates.resume_parser import parse_resume_text

# Scrambled layout mimicking Sreenubabu Y Lead Python Developer.pdf extraction order
SREENUBABU_FIXTURE = """
PROFESSIONAL SUMMARY
Senior Data Engineer with 7+ years of experience designing, building,
and modernizing large-scale data platforms across cloud
environments, with strong hands-on expertise in Google Cloud
Platform (GCP) and AWS.
WORK HISTORY
Konkasoft Llc - Senior Data Engineer
10/2018 - 12/2025
Project:Banking & Insurance Data Platform Modernization
srinubabu1307@gmail.com
SKILLS
EDUCATION
2008
SISTAM College, Srikakulam
Bachelor of Technology (B.Tech)
Designed and implemented end-to-end ETL/ELT pipelines using
Python, SQL, PySpark, and Databricks to ingest and transform large-
scale banking and insurance datasets.
ETL / ELT Pipeline Development	●
Data Modeling (Star / Snowflake)	●
Python, SQL, PySpark	●
MongoDB	●
Databricks	●
Azure Data Factory, ADLS, Azure SQL
AWS S3, Lambda, Glue	●
Delta Lake, Lakehouse Architecture
Snowflake	●
GCP	●
GCS	●
Cloud Data Fusion	●
BigQuery(Data warehousing, Query Optimization)
Kafka	●
Power BI	●
Tableau	●
+91 7032598703
Sreenubabu Y
"""


def test_parse_scrambled_data_engineer_resume():
    result = parse_resume_text(SREENUBABU_FIXTURE)

    assert result["email"] == "srinubabu1307@gmail.com"
    assert "7032598703" in result["phone"].replace(" ", "").replace("-", "")
    assert result["name"] == "Sreenubabu Y"
    assert len(result["skills"]) > 0
    assert any("python" in s.lower() or "pyspark" in s.lower() for s in result["skills"])

    exp = result["experience"]
    assert len(exp) >= 1
    assert any(
        "konkasoft" in (e.get("fld_company_name") or "").lower()
        or "konkasoft" in (e.get("fld_designation") or "").lower()
        for e in exp
    )

    edu = result["education"]
    assert len(edu) >= 1
    assert any("b.tech" in (e.get("fld_degree") or "").lower() or "bachelor" in (e.get("fld_degree") or "").lower() for e in edu)


def test_parse_extracts_email_when_only_contact_field():
    text = "John Doe\njohn@example.com\n+1 555 123 4567\n"
    result = parse_resume_text(text)
    assert result["email"] == "john@example.com"
    assert "5551234567" in result["phone"].replace(" ", "").replace("-", "")
