import pathlib, json

ROOT = pathlib.Path("docs")

TREE = {
"00_Project_Management": ["01_Project_Overview.md","02_Project_Charter.md","03_Project_Objectives.md","04_Project_Scope.md","05_Project_Feasibility_Study.md","06_Project_Roadmap.md","07_Development_Phases.md","08_Team_and_Responsibilities.md","09_Risk_Register.md","10_Decision_Register.md","11_Documentation_Change_Log.md"],
"01_Requirements_and_Analysis": ["01_Stakeholder_Analysis.md","02_User_Requirements.md","03_Functional_Requirements.md","04_Non_Functional_Requirements.md","05_System_Requirements.md","06_Hardware_Requirements.md","07_Software_Requirements.md","08_AI_Requirements.md","09_Digital_Twin_Requirements.md","10_Use_Case_Specification.md","11_User_Stories.md","12_Acceptance_Criteria.md","13_Requirements_Traceability_Matrix.csv"],
"02_System_Architecture": ["01_System_Architecture_Overview.md","02_High_Level_Architecture.md","03_Low_Level_Architecture.md","04_Technology_Stack.md","05_Architecture_Decision_Records.md","06_Component_Architecture.md","07_Data_Flow_Architecture.md","08_Communication_Architecture.md","09_Deployment_Architecture.md","10_Architecture_Diagrams.md"],
"03_UI_UX_Design": ["01_UI_UX_Guidelines.md","02_Design_System.md","03_Color_Typography_Standards.md","04_Navigation_Structure.md","05_Page_and_Screen_Specifications.md","06_Dashboard_Design.md","07_Responsive_Design.md","08_Accessibility_Requirements.md","09_UI_Component_Specifications.md"],
"04_Database_Design": ["01_SQLite_Database_Architecture.md","02_Entity_Relationship_Diagram.md","03_Database_Schema.md","04_Table_and_Field_Dictionary.md","05_Relationships_and_Constraints.md","06_Indexes_and_Query_Strategy.md","07_Database_Migrations.md","08_Data_Retention_and_Archival.md","09_Database_Backup_and_Restore.md","10_Database_Integrity_Testing.md"],
"05_Backend_and_API": ["01_Backend_Architecture.md","02_FastAPI_Project_Structure.md","03_API_Standards.md","04_API_Endpoint_Documentation.md","05_Request_Response_Schemas.md","06_Authentication_API.md","07_Device_and_Robot_API.md","08_Sensor_and_Telemetry_API.md","09_Irrigation_API.md","10_AI_API.md","11_Alert_and_Report_API.md","12_Error_Handling.md","13_API_Testing_Specification.md"],
"06_Frontend_Development": ["01_NextJS_Architecture.md","02_Frontend_Project_Structure.md","03_Routing_and_Navigation.md","04_Component_Architecture.md","05_State_and_Data_Management.md","06_API_Integration.md","07_Authentication_and_Route_Guards.md","08_Charts_and_Visualization.md","09_GPS_Map_Integration.md","10_Error_and_Loading_States.md","11_Frontend_Testing.md"],
"07_IoT_and_Communication": ["01_IoT_Architecture.md","02_MQTT_Architecture.md","03_MQTT_Topic_Structure.md","04_MQTT_Message_Schemas.md","05_Mosquitto_Configuration.md","06_Paho_MQTT_Integration.md","07_Device_Authentication.md","08_Telemetry_Transmission.md","09_Command_and_Acknowledgement_Flow.md","10_Offline_and_Reconnection_Handling.md","11_IoT_Integration_Testing.md"],
"08_Hardware_and_Electronics": ["01_Hardware_Architecture.md","02_Bill_of_Materials.md","03_Component_Selection_and_Justification.md","04_ESP32_Architecture.md","05_Motor_and_Driver_Design.md","06_Sensor_Integration.md","07_Irrigation_Hardware.md","08_Battery_and_Solar_Design.md","09_Power_Budget_and_Calculations.md","10_GPIO_Pin_Mapping.md","11_Circuit_Diagrams.md","12_Wiring_Diagrams.md","13_Enclosure_and_Mechanical_Design.md","14_Emergency_Stop_and_Safety.md","15_Hardware_Testing.md"],
"09_Firmware_Development": ["01_Firmware_Architecture.md","02_ESP32_Development_Setup.md","03_GPIO_and_Peripheral_Configuration.md","04_Motor_Control_Logic.md","05_Sensor_Reading_Logic.md","06_GPS_Integration.md","07_Pump_Control_Logic.md","08_Battery_Monitoring.md","09_MQTT_Firmware_Integration.md","10_Fault_Handling_and_Failsafes.md","11_Firmware_Testing.md"],
"10_Digital_Twin": ["01_Digital_Twin_Architecture.md","02_ThreeJS_Integration.md","03_Rover_3D_Model_Specification.md","04_3D_Asset_Requirements.md","05_Real_Time_State_Synchronization.md","06_Movement_and_Animation_Logic.md","07_Sensor_Visualization.md","08_Battery_and_Irrigation_Visualization.md","09_Fault_and_Status_Visualization.md","10_Digital_Twin_Validation.md"],
"11_AI_and_Machine_Learning": ["01_AI_System_Architecture.md","02_Crop_Scope_and_Classes.md","03_Dataset_Inventory.md","04_Dataset_Licensing_and_Sources.md","05_Data_Cleaning_and_Integrity.md","06_Data_Annotation_Standards.md","07_Train_Validation_Test_Split.md","08_Disease_Identification_Model.md","09_Pest_Identification_Model.md","10_Nutrient_Deficiency_Model.md","11_Fertilizer_Recommendation_Engine.md","12_Pest_and_Disease_Advisory_Engine.md","13_Model_Training_Configuration.md","14_Model_Evaluation_and_Metrics.md","15_Model_Versioning_and_Registry.md","16_Model_Deployment_and_Integration.md","17_AI_Limitations_and_Uncertainty.md"],
"12_Testing_and_Quality_Assurance": ["01_Testing_Strategy.md","02_Test_Plan.md","03_Unit_Testing.md","04_Integration_Testing.md","05_API_Testing.md","06_Frontend_Testing.md","07_Database_Testing.md","08_IoT_and_Firmware_Testing.md","09_Hardware_Testing.md","10_AI_Model_Testing.md","11_Digital_Twin_Testing.md","12_Performance_and_Reliability_Testing.md","13_User_Acceptance_Testing.md","14_Defect_Register.csv","15_Test_Evidence_Register.csv"],
"13_Deployment_and_Maintenance": ["01_Development_Environment_Setup.md","02_Environment_Configuration.md","03_Deployment_Architecture.md","04_Application_Deployment.md","05_MQTT_Broker_Deployment.md","06_Database_Deployment.md","07_AI_Model_Deployment.md","08_Monitoring_and_Logging.md","09_Backup_and_Recovery.md","10_Update_and_Maintenance.md","11_Troubleshooting_Guide.md"],
"14_Final_Report_and_Delivery": ["01_Project_Final_Report.md","02_Implementation_Summary.md","03_Results_and_Evaluation.md","04_Limitations_and_Future_Scope.md","05_Demonstration_Script.md","06_User_Manual.md","07_Installation_and_Setup_Manual.md","08_Maintenance_Manual.md","09_References_and_Bibliography.md","10_Project_Delivery_Checklist.md"],
}

PREFIX = {"00":"PM","01":"REQ","02":"ARCH","03":"UX","04":"DB","05":"API","06":"FE","07":"IOT","08":"HW","09":"FW","10":"TW","11":"AI","12":"QA","13":"DEP","14":"FIN"}

RELATED = {
"00_Project_Management": ["`00_Project_Management/FT-PM-01_Documentation_Master_Index.md`", "`00_Project_Management/FT-PM-02_Document_Control_and_Naming_Standard.md`", "`00_Project_Management/FT-PM-03_Decision_Register.md`", "`00_Project_Management/FT-PM-04_Assumptions_Register.md`", "`00_Project_Management/FT-PM-05_Glossary_and_Terminology.md`", "`03_System_Architecture/ADR-001-Technology-Stack.md`"],
"01_Requirements_and_Analysis": ["`01_Project_Foundation/FT-DOC-03_Objectives_and_Scope.md`", "`01_Project_Foundation/FT-DOC-06_Stakeholder_and_User_Requirements.md`", "`02_Requirements/FT-DOC-07_Requirements_Specification.md`", "`01_Project_Foundation/FT-DOC-08_Scope_Exclusions_and_Assumptions.md`", "`15_Security_and_Privacy/02_FARMTWIN_SECURITY_REQUIREMENTS.md`"],
"02_System_Architecture": ["`03_System_Architecture/FT-DOC-09_System_Architecture_Document.md`", "`03_System_Architecture/FT-DOC-11_Software_Architecture_Document.md`", "`03_System_Architecture/FT-DOC-12_IoT_Communication_Architecture.md`", "`03_System_Architecture/FT-DOC-15_Data_Flow_Diagrams.md`", "`04_Software_Design/FT-DOC-19_Component_Diagram.md`", "`03_System_Architecture/FT-DOC-20_Deployment_Architecture.md`", "`03_System_Architecture/ADR-001-Technology-Stack.md`"],
"03_UI_UX_Design": ["`02_Requirements/FT-DOC-07_Requirements_Specification.md` (FR-M03-03, NFR-USE-01..06)", "`03_System_Architecture/FT-DOC-09_System_Architecture_Document.md` (C-WEB, C-DT, C-MAP, C-CH)", "`03_System_Architecture/ADR-001-Technology-Stack.md` (Next.js, React, TypeScript, CSS)"],
"04_Database_Design": ["`03_System_Architecture/ADR-001-Technology-Stack.md` (DBR-01..DBR-10)", "`15_Security_and_Privacy/09_DATABASE_AND_DATA_SECURITY.md`", "`03_System_Architecture/FT-DOC-20_Deployment_Architecture.md`", "FT-DOC-21..23 are planned in Batch 4"],
"05_Backend_and_API": ["`03_System_Architecture/FT-DOC-11_Software_Architecture_Document.md`", "`03_System_Architecture/FT-DOC-12_IoT_Communication_Architecture.md`", "`04_Software_Design/FT-DOC-18_Sequence_Diagrams.md`", "`04_Software_Design/FT-DOC-19_Component_Diagram.md`", "`15_Security_and_Privacy/07_API_AND_WEBSOCKET_SECURITY.md`", "FT-DOC-24..25 are planned in Batch 4"],
"06_Frontend_Development": ["`03_System_Architecture/FT-DOC-11_Software_Architecture_Document.md`", "`03_System_Architecture/ADR-001-Technology-Stack.md`", "`15_Security_and_Privacy/07_API_AND_WEBSOCKET_SECURITY.md`", "`15_Security_and_Privacy/12_DIGITAL_TWIN_SECURITY.md`"],
"07_IoT_and_Communication": ["`03_System_Architecture/FT-DOC-12_IoT_Communication_Architecture.md`", "`04_Software_Design/FT-DOC-18_Sequence_Diagrams.md`", "`15_Security_and_Privacy/08_MQTT_AND_ESP32_SECURITY.md`", "FT-DOC-25 and FT-DOC-27 are planned in Batch 4"],
"08_Hardware_and_Electronics": ["`05_Hardware_Design/FT-DOC-10_Hardware_Architecture_Document.md`", "`15_Security_and_Privacy/13_HARDWARE_AND_PHYSICAL_SAFETY.md`", "FT-DOC-28..32 and FT-DOC-35 are planned in Batch 5"],
"09_Firmware_Development": ["`05_Hardware_Design/FT-DOC-10_Hardware_Architecture_Document.md`", "`03_System_Architecture/FT-DOC-12_IoT_Communication_Architecture.md`", "`15_Security_and_Privacy/08_MQTT_AND_ESP32_SECURITY.md`", "`15_Security_and_Privacy/13_HARDWARE_AND_PHYSICAL_SAFETY.md`", "FT-DOC-33..34 are planned in Batch 5"],
"10_Digital_Twin": ["`03_System_Architecture/FT-DOC-09_System_Architecture_Document.md`", "`03_System_Architecture/FT-DOC-11_Software_Architecture_Document.md`", "`15_Security_and_Privacy/12_DIGITAL_TWIN_SECURITY.md`", "FT-DOC-13 is planned in Batch 6"],
"11_AI_and_Machine_Learning": ["`02_Requirements/FT-DOC-07_Requirements_Specification.md` (M19..M22)", "`15_Security_and_Privacy/11_AI_AND_ML_SECURITY.md`", "FT-DOC-14 and FT-DOC-36..43 are planned in Batch 6"],
"12_Testing_and_Quality_Assurance": ["`02_Requirements/FT-DOC-07_Requirements_Specification.md` (TC test groups)", "`15_Security_and_Privacy/15_SECURITY_TEST_PLAN.md` (ST tests)", "`15_Security_and_Privacy/15_SECURITY_TEST_PLAN.md` evidence format", "FT-DOC-49..56 are planned in Batch 7; FT-DOC-64 in Batch 8"],
"13_Deployment_and_Maintenance": ["`03_System_Architecture/FT-DOC-20_Deployment_Architecture.md`", "`15_Security_and_Privacy/10_SECRETS_AND_DEPENDENCY_MANAGEMENT.md`", "`15_Security_and_Privacy/19_BACKUP_AND_RECOVERY_SECURITY.md`", "FT-DOC-66..68 are planned in Batch 8"],
"14_Final_Report_and_Delivery": ["`01_Project_Foundation/FT-DOC-01_Project_Overview_and_Abstract.md`", "`00_Project_Management/FT-PM-01_Documentation_Master_Index.md`", "FT-DOC-69 is planned in Batch 8; result claims need real evaluation and test evidence"],
}

CSV_HEADERS = {
"13_Requirements_Traceability_Matrix.csv": "Requirement_ID,Requirement_Type,Module,Phase,Stakeholder_Requirement_ID,Objective_ID,Design_Reference,Test_ID,Status,Remarks",
"14_Defect_Register.csv": "Defect_ID,Title,Description,Module,Severity,Priority,Found_Date,Environment,Steps_to_Reproduce,Expected_Result,Actual_Result,Status,Owner,Fix_Commit,Retest_Date,Retest_Result,Evidence_Reference,Remarks",
"15_Test_Evidence_Register.csv": "Evidence_ID,Test_ID,Test_Type,Date_UTC,Environment,Build_Commit,Result,Evidence_Path,Tester,Remarks",
}

def title_of(fname):
    stem = fname.rsplit(".", 1)[0]
    stem = stem.split("_", 1)[1] if stem[:2].isdigit() else stem
    return stem.replace("_", " ")

present, created, skipped = [], [], []
for folder, files in TREE.items():
    d = ROOT / folder
    d.mkdir(parents=True, exist_ok=True)
    prefix = PREFIX[folder[:2]]
    for fname in files:
        p = d / fname
        if p.exists():
            present.append(str(p)); continue
        if fname.endswith(".csv"):
            p.write_text(CSV_HEADERS[fname] + "\n", encoding="utf-8")
            created.append(str(p)); continue
        num = fname[:2]
        docid = f"PLAN-{prefix}-{num}"
        title = title_of(fname)
        related = "\n".join(f"- {r}" for r in RELATED[folder])
        text = f"""# {title}

| Field | Value |
|---|---|
| Document ID | {docid} |
| Title | {title} |
| Version | 0.1.0 |
| Status | Draft – skeleton for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created from the {folder} structure request |

## 1. Purpose

This file reserves the place for **{title}** in the `{folder}` structure. It is a skeleton. It holds no design content, no test result and no implementation claim.

## 2. Current status

| Item | State |
|---|---|
| Content | Skeleton only – needs writing or consolidation |
| Design approved | No |
| Implemented | No |
| Tested | No |

## 3. Planned content

Write the content for {title.lower()} with real facts only. Use the ID rules in `00_Project_Management/FT-PM-02_Document_Control_and_Naming_Standard.md`. Do not invent ratings, metrics, dataset facts or test results. Mark open points as `Pending decision`, `To be verified` or link to DEC, ASM, OQ IDs.

## 4. Authoritative related documents

The existing FT documentation set remains the source of truth until the owner approves a merge (DEC-014):

{related}

## 5. Open items

| Ref | Item |
|---|---|
| DEC-014 | Relation between this numbered tree and the FT-DOC / FT-PM set |
"""
        p.write_text(text, encoding="utf-8")
        created.append(str(p))

# Security folder missing two files: placeholders only, clearly marked
sec = ROOT / "15_Security_and_Privacy"
p01 = sec / "01_UNIVERSAL_SECURITY_CHECKLIST.md"
if not p01.exists():
    p01.write_text("""# Universal Software Security Framework V1.0 – 300 Security Requirements (Checklist)

| Field | Value |
|---|---|
| Document ID | SEC-CHK |
| Title | Universal Security Checklist |
| Version | 0.1.0 |
| Status | Draft – PLACEHOLDER, source text missing |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Placeholder file created; original 300-item checklist text not received |

## 1. IMPORTANT

**This is not the checklist.** The original text of the Universal Software Security Framework V1.0 (25 categories, 300 requirements) has not been received. This file only reserves the path.

Do not write, guess or reconstruct SEC-001..SEC-300 from memory. Replace this file with the exact uploaded checklist, verbatim, before any mapping or verification claim.

## 2. Needed content

| Item | Value |
|---|---|
| Source | Uploaded checklist document (owner) |
| Items expected | 300 (checklist items 1–300, control IDs SEC-001..SEC-300) |
| Categories expected | 25 |
| Rule | Keep original IDs, categories and wording. Do not remove, renumber, merge or rewrite. |
| Next step after receipt | Build `03_SECURITY_CONTROL_REGISTER.csv` using `00_SECURITY_FRAMEWORK_BASELINE.md`, Section 7 |

## 3. Open items

| Ref | Item |
|---|---|
| BLK-01 | Original checklist text not received |
""", encoding="utf-8")
    created.append(str(p01))
else:
    present.append(str(p01))

p03 = sec / "03_SECURITY_CONTROL_REGISTER.csv"
if not p03.exists():
    p03.write_text("Control_ID,Original_Category,Original_Requirement,FarmTwin_Applicability,Applicability_Reason,Priority,Related_Module,Implementation_Requirement,Source_File,Test_ID,Verification_Method,Evidence_Reference,Status,Risk,Reviewer,Last_Verified_Date,Remarks\n", encoding="utf-8")
    created.append(str(p03))
else:
    present.append(str(p03))

# diagram subfolders
subdirs = ["system_architecture","use_case","data_flow","database_erd","api_sequence","mqtt_communication","hardware_circuit","firmware_flow","digital_twin","ai_ml_pipeline","security_threat_model","deployment"]
for sd in subdirs:
    d = ROOT / "diagrams" / sd
    d.mkdir(parents=True, exist_ok=True)
    gk = d / ".gitkeep"
    if not gk.exists():
        gk.write_text("", encoding="utf-8")
        created.append(str(gk))
    else:
        present.append(str(gk))

print("present before:", len(present))
print("created:", len(created))
print("md created:", sum(1 for c in created if c.endswith(".md")))
print("csv created:", sum(1 for c in created if c.endswith(".csv")))
print("subfolders created/kept:", len(subdirs))
