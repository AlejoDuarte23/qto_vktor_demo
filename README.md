# Quantity Take-Off App

- Viktor application for extracting quantity data from Revit models in Autodesk Construction Cloud.
- Select a Revit file, choose filtering criteria (Family Name, Category Type, etc.), and generate quantity reports.
- Uses AEC Data Model GraphQL API for element data extraction.

# Setup

- Clone the repository and setup a [APS integration](https://docs.viktor.ai/docs/create-apps/software-integrations/autodesk-platform-services/) on your VIKTOR platform.
- Enable the ACC API by following [these steps](https://aps.autodesk.com/en/docs/aecdatamodel/v1/developers_guide/onboarding/)
- If your ACC is not on the US region, you will need to update the region in `query.py`, line 12. Available regions are `US`(default), `EMEA` (Europe/Middle East/Africa) and `AUS` (APAC).