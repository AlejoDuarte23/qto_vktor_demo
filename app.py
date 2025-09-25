import viktor as vkt
import re
from query import get_quantity_takeoff


def extract_project_id_from_url(url: str) -> str:
    pattern = r'/projects/([^/]+)/'
    match = re.search(pattern, url)
    return match.group(1)

class Parametrization(vkt.Parametrization):
    title = vkt.Text("""# Quantity Take-Off
This application allows you to visualize and extract quantity data from your Revit models. 
Select a file from your Autodesk Construction Cloud hub and choose your filtering criteria to generate detailed quantity reports.""")
    
    revit_file = vkt.AutodeskFileField("## Select Revit File from Hub", oauth2_integration="aps-integration-viktor")
    br1 = vkt.LineBreak()
    text2 = vkt.Text("## Take-Off Filter Options")

    categories = vkt.OptionField("Select Category Type", options=["Revit Category Type Id", "Family Name", "Element Name"], default="Family Name")

class Controller(vkt.Controller):

    parametrization = Parametrization

    @vkt.AutodeskView("Revit Model", duration_guess=30)
    def autodesk_view(self, params, **kwargs):
        integration = vkt.external.OAuth2Integration("aps-integration-viktor")
        token = integration.get_access_token()
        revit_file_last_version = params.revit_file.get_latest_version(token)
        urn = revit_file_last_version.urn
        return vkt.AutodeskResult(autodesk_file=urn, access_token=token)
        
    @vkt.TableView("Quantity Take off", duration_guess=40)
    def get_qto(self, params, **kwargs):
        integration = vkt.external.OAuth2Integration("aps-integration-viktor")
        token = integration.get_access_token()
        
        url = params.revit_file.url
        if not url:
            raise vkt.UserException("Please select a Revit File first.")

        lineage_urn = url.split('/items/')[-1]
        project_id = extract_project_id_from_url(url)
        
        filter_by = params.categories
        qto_results = get_quantity_takeoff(token, project_id, lineage_urn, filter_by)
        
        if isinstance(qto_results, dict) and "Error" in qto_results:
             raise vkt.UserException(f"An error occurred: {qto_results['Error']}")

        # Filter out empty/missing values and sort by count (descending)
        filtered_results = []
        
        for category, count in qto_results.items():
            if not (category.startswith("No ") or category.startswith("Empty ")):
                filtered_results.append([category, count])
        
        # Sort by count (descending)
        data = sorted(filtered_results, key=lambda x: x[1], reverse=True)
        
        return vkt.TableResult(
            data, 
            column_headers=[filter_by, "Count"]
        )