import requests


def get_quantity_takeoff(access_token: str, project_id: str, model_urn: str, filter_by: str = "Family Name") -> dict:
    """
    Performs a quantity takeoff by counting elements by category for a given model.
    """
    graphql_url = "https://developer.api.autodesk.com/aec/graphql"
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json',
        'Region': 'US'  # US is the default region, but you can change it to EMEA or AUS
    }
    
    # Find the target model's elementGroupId using its URN
    
    if project_id.startswith('b.'):
        projects_query = """
        query GetProjects {
          hubs {
            results {
              id
              name
              projects {
                results {
                  id
                  name
                  alternativeIdentifiers {
                    dataManagementAPIProjectId
                  }
                }
              }
            }
          }
        }
        """
        
        try:
            proj_res = requests.post(graphql_url, headers=headers, json={"query": projects_query})
            if proj_res.status_code == 200:
                proj_data = proj_res.json()
                if 'data' in proj_data:
                    if len(proj_data["data"]["hubs"]["results"]) == 0:
                        raise RuntimeError("No hubs found. Please check if the ACC API is enabled, and the region in line `12`is set to your ACC region.")
                    for hub in proj_data['data']['hubs']['results']:
                        for project in hub['projects']['results']:
                            alt_ids = project.get('alternativeIdentifiers', {})
                            if alt_ids.get('dataManagementAPIProjectId') == project_id:
                                project_id = project['id']
                                break
        except Exception:
            pass
    
    element_group_id = None
    element_groups_query = """
    query GetElementGroups($projectId: ID!, $pagination: PaginationInput) {
      elementGroupsByProject(projectId: $projectId, pagination: $pagination) {
        results {
          id
          alternativeIdentifiers {
            fileUrn
            fileVersionUrn
          }
        }
        pagination {
          cursor
        }
      }
    }
    """
    next_cursor = None
    while not element_group_id:
        variables = {"projectId": project_id}
        if next_cursor:
            variables["pagination"] = {"cursor": next_cursor}
        else:
            variables["pagination"] = {"limit": 100}  # Get up to 100 results per page
        
        request_payload = {
            "query": element_groups_query, 
            "variables": variables
        }
        
        res = requests.post(graphql_url, headers=headers, json=request_payload)
        res.raise_for_status()
        data = res.json()

        if 'errors' in data:
            raise RuntimeError(f"GraphQL error finding element group: {data['errors']}")

        groups_data = data['data']['elementGroupsByProject']
        for group in groups_data['results']:
            alt_ids = group.get('alternativeIdentifiers', {})
            # Check both fileUrn (lineage) and fileVersionUrn 
            if (alt_ids.get('fileUrn') == model_urn or 
                alt_ids.get('fileVersionUrn') == model_urn or
                (alt_ids.get('fileUrn') and model_urn in alt_ids.get('fileUrn', '')) or
                (alt_ids.get('fileVersionUrn') and model_urn in alt_ids.get('fileVersionUrn', ''))):
                element_group_id = group['id']
                break
        
        next_cursor = groups_data.get('pagination', {}).get('cursor')
        if not next_cursor and not element_group_id:
            raise FileNotFoundError(f"Model with URN {model_urn} not found in project {project_id}.")

    # Retrieve all elements from the identified element group
    elements_query = """
    query GetAllElements($elementGroupId: ID!, $pagination: PaginationInput) {
      elementsByElementGroup(elementGroupId: $elementGroupId, pagination: $pagination) {
        results {
          properties {
            results {
              name
              value
            }
          }
        }
        pagination {
          cursor
        }
      }
    }
    """
    all_elements = []
    next_cursor = None
    page_count = 0
    max_pages = 5 # For tesing!
    
    while page_count < max_pages:
        page_count += 1
        variables = {"elementGroupId": element_group_id}
        if next_cursor:
            variables["pagination"] = {"cursor": next_cursor}
        else:
            variables["pagination"] = {"limit": 100}  # Get up to 100 results per page
        
        resp = requests.post(graphql_url, headers=headers, json={
            "query": elements_query, "variables": variables
        })
        resp.raise_for_status()
        result = resp.json()

        if 'errors' in result:
            raise RuntimeError(f"GraphQL error fetching elements: {result['errors']}")

        elem_page = result['data']['elementsByElementGroup']
        page_elements = elem_page['results']
        all_elements.extend(page_elements)
        
        next_cursor = elem_page.get('pagination', {}).get('cursor')
        if not next_cursor:
            break
        elif page_count >= max_pages:
            break

    # Count elements by the selected filter property
    type_counts = {}
    
    for elem in all_elements:
        category = f"No {filter_by}"
        props = elem.get('properties', {}).get('results', [])
        for prop in props:
            if prop.get('name') == filter_by:
                value = prop.get('value')
                if value and str(value).strip():  # Check if value exists and is not empty/whitespace
                    category = str(value).strip()
                else:
                    category = f"Empty {filter_by}"
                break
        type_counts[category] = type_counts.get(category, 0) + 1
    
    return type_counts
