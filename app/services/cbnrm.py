"""Botswana-local Community-Based Natural Resources Management workspace."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any

BOTSWANA_CBNRM = {
 "jurisdiction":"Botswana","country_code":"BWA","country_m49":72,
 "primary_law":{"title":"Community Based Natural Resources Management Act, 2025","act_number":"Act 18 of 2025","commencement":"2026-01-12","official_source":"https://elaws.gov.bw/principal-legislation/community-based-natural-resources-management/","status":"official e-Laws portal listing; verify consolidated provisions and subsidiary instruments before compliance decisions"},
 "policy_reference":{"title":"Community Based Natural Resources Management Policy","year":2007,"source":"https://www.fao.org/faolex/en/documents/LEX-FAOC196849/community-based-natural-resources-management-policy-bwa-2007","status":"historical policy reference; read alongside 2025 Act and current regulations"},
 "community_governance":["community membership and representation","community consultation and Kgotla decision records","Community Based Organisation (CBO) governance","board and committee roles","conflict-of-interest declarations","grievances and dispute resolution","community consent and data permissions"],
 "natural_resource_themes":["wildlife and habitat","tourism and concessions","veld products and veld resources","rangelands and grazing","forests and veld fires","water resources and wetlands","fisheries and aquatic resources","biodiversity and ecosystem services","cultural and archaeological heritage","climate adaptation and drought resilience"],
 "spatial_layers":["community area and settlement boundaries","Wildlife Management Areas (WMA)","Controlled Hunting Areas (CHA)","protected areas and buffer zones","community use zones and concessions","grazing blocks and livestock routes","water points and wetlands","wildlife corridors and monitoring areas","veld product harvesting areas","tourism assets and cultural heritage zones"],
 "planning_and_monitoring":["community natural resource management plan","land use and zoning plan","resource inventory and baseline","wildlife and habitat monitoring","rangeland condition and grazing pressure","water availability and quality","fire and drought risk","tourism and enterprise performance","benefit-sharing and distribution records","annual work plan and budget","financial statements and audit evidence","safeguards and grievance register"],
 "livelihood_and_benefit_indicators":["household/community benefit distribution","local employment and procurement","community enterprise revenue and costs","tourism income and visitor pressure","veld product value chains","youth and women's participation","skills and capacity development","conservation outcomes","resource condition and resilience"],
 "safeguards":["community-controlled access to identifiable personal data","role-based access to financial and governance records","sensitive species, nest, den, archaeological and sacred-site coordinates generalised or restricted","document consent, purpose, retention and sharing permissions","do not treat modelled habitat or remote sensing detections as confirmed presence"],
 "localisation":{"language_profiles":["English","Setswana"],"administrative_context":"District, sub-district, village/settlement and customary community structures; validate official boundary and name datasets before use","units":"SI units; Pula (BWP) for finance","time_zone":"Africa/Gaborone","coordinate_reference":"WGS 84 for exchange; preserve source CRS and transform explicitly"},
}

def cbnrm_catalogue()->dict:
 return {"profile":BOTSWANA_CBNRM,
         "data_model":{"community":{"id":"string","name":"string","district":"string","settlements":["string"],"geometry":"GeoJSON geometry","governance_status":"string"},
          "organisation":{"id":"string","community_id":"string","legal_form":"string","registration_reference":"restricted string","board_records":"permission-controlled"},
          "resource_area":{"id":"string","community_id":"string","resource_type":"string","geometry":"GeoJSON geometry","rights_reference":"string","validity_period":"date range"},
          "management_plan":{"id":"string","community_id":"string","version":"string","period":"date range","objectives":["string"],"activities":["string"],"indicators":["string"],"approvals":"evidence references"},
          "monitoring_observation":{"id":"string","resource_area_id":"string","indicator":"string","value":"number/string","unit":"string","observed_at":"ISO-8601","geometry":"Point or polygon","method":"string","source":"string","quality_flag":"string"},
          "benefit_record":{"id":"string","community_id":"string","period":"string","category":"string","amount_bwp":"number","beneficiary_group":"aggregated group only","evidence_ref":"string"},
          "grievance":{"id":"string","community_id":"string","category":"string","status":"string","personal_data":"restricted; never expose in public dashboards"}},
         "notice":"This is a GGE data/workflow schema, not a legal interpretation of every statutory requirement. The Act and its regulations control."}

def validate_cb_nrm_project(project:dict[str,Any])->dict:
 required=("project_name","community_id","district","resource_themes","management_plan_period","consultation_evidence")
 missing=[k for k in required if not project.get(k)]
 if missing: raise ValueError("Missing CBNRM planning fields: "+", ".join(missing))
 if not isinstance(project["resource_themes"],list) or not project["resource_themes"]:
  raise ValueError("resource_themes must be a non-empty list.")
 allowed=set(BOTSWANA_CBNRM["natural_resource_themes"])
 unknown=[x for x in project["resource_themes"] if x not in allowed]
 if unknown: raise ValueError("Unrecognised resource themes: "+", ".join(unknown))
 return {"valid_for_initial_screening":True,"jurisdiction":"Botswana","project_name":project["project_name"],
         "checks":["required planning fields present","resource themes recognised"],
         "outstanding_verification":["CBO legal status and registration","community governance and decision validity","land/resource rights and boundaries","current permits, quotas and concession conditions","applicable environmental assessment and sector laws","benefit-sharing arrangements and financial controls","safeguards, consent and grievance arrangements"],
         "warning":"Initial completeness screen only; not a statutory approval, rights determination or legal compliance certificate."}
