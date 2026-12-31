from pydantic import BaseModel


class FhirResourceMeta(BaseModel):
    canonical_url: str
    name: str
    title: str | None = None
    type: str
    fhir_version: str
    package_name: str
    package_version: str
    resource_type: str | None = None
    summary_text: str | None = None
