"""
BCF Generator - Create BCF files for duplicate GUID issues

BCF (BIM Collaboration Format) is an open format for issue tracking in BIM workflows.
"""

import zipfile
import io
from datetime import datetime
import uuid
import xml.etree.ElementTree as ET
from xml.dom import minidom


def prettify_xml(elem):
    """Return a pretty-printed XML string for the Element."""
    rough_string = ET.tostring(elem, encoding='unicode')
    reparsed = minidom.parseString(rough_string)
    return reparsed.toprettyxml(indent="  ")


def generate_bcf_file(results, project_name="BIM Project"):
    """
    Generate a BCF file with issues for duplicate GUIDs.

    Args:
        results: List of analysis results from check_file_for_duplicates
        project_name: Name of the project

    Returns:
        BytesIO: BCF file as a zip archive
    """
    bcf_buffer = io.BytesIO()

    with zipfile.ZipFile(bcf_buffer, 'w', zipfile.ZIP_DEFLATED) as bcf_zip:
        # Create bcf.version file
        version_content = """<?xml version="1.0" encoding="UTF-8"?>
<Version VersionId="2.1" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="version.xsd">
    <DetailedVersion>2.1</DetailedVersion>
</Version>"""
        bcf_zip.writestr('bcf.version', version_content)

        # Create project.bcfp file
        project_root = ET.Element('ProjectExtension')
        project_elem = ET.SubElement(project_root, 'Project', ProjectId=str(uuid.uuid4()))
        name_elem = ET.SubElement(project_elem, 'Name')
        name_elem.text = project_name

        bcf_zip.writestr('project.bcfp', prettify_xml(project_root))

        # Create markup.bcf file (index of all topics)
        markup_root = ET.Element('Markup')

        topic_counter = 0

        # Generate topics for each file with duplicates
        for result in results:
            if len(result['duplicates']) == 0:
                continue

            file_name = result['file']
            duplicates = result['duplicates']

            # Create one topic per duplicate GUID
            for guid, entities in duplicates.items():
                topic_counter += 1
                topic_guid = str(uuid.uuid4())

                # Create topic folder
                topic_folder = f"{topic_guid}/"

                # Create markup.bcf for this topic
                topic_markup = ET.Element('Markup')
                topic_elem = ET.SubElement(topic_markup, 'Topic',
                                          Guid=topic_guid,
                                          TopicType="Error",
                                          TopicStatus="Open")

                # Title
                title_elem = ET.SubElement(topic_elem, 'Title')
                title_elem.text = f"Duplikat GUID: {guid}"

                # Priority
                priority_elem = ET.SubElement(topic_elem, 'Priority')
                count = len(entities)
                if count >= 6:
                    priority_elem.text = "Critical"
                elif count >= 4:
                    priority_elem.text = "Major"
                else:
                    priority_elem.text = "Normal"

                # Creation date
                creation_date = ET.SubElement(topic_elem, 'CreationDate')
                creation_date.text = datetime.now().isoformat()

                # Creation author
                author = ET.SubElement(topic_elem, 'CreationAuthor')
                author.text = "GUID Duplikatsjekk (Skiplum)"

                # Modified date
                modified_date = ET.SubElement(topic_elem, 'ModifiedDate')
                modified_date.text = datetime.now().isoformat()

                # Description
                description = ET.SubElement(topic_elem, 'Description')
                entity_list = "\n".join([
                    f"- IFC Step ID #{e['id']}: {e['type']} - {e.get('name', 'Uten navn')}" +
                    (f"\n  Etasje: {e['storey']}" if e.get('storey') else "") +
                    (f"\n  BATID: {e['batid']}" if e.get('batid') else "") +
                    (f"\n  Tag: {e['tag']}" if e.get('tag') else "") +
                    (f"\n  ObjectType: {e['object_type']}" if e.get('object_type') else "") +
                    (f"\n  PredefinedType: {e['predefined_type']}" if e.get('predefined_type') else "")
                    for e in entities
                ])
                description.text = f"""Fant {count} elementer med samme GlobalId i fil: {file_name}

GlobalId: {guid}

Berørte elementer (bruk IFC Step ID for å finne i kildefil):
{entity_list}

Solibri viser disse med suffix .000001, .000002, etc.

Hvordan fikse:
1. Åpne IFC-filen i en teksteditor
2. Søk etter IFC Step ID (f.eks. #{entities[0]['id']})
3. Erstatt GlobalId med ny unik GUID
4. Gjenta for alle berørte elementer

Dette er en kritisk feil - hver GlobalId skal være unik i hele IFC-modellen."""

                # Reference links - add the GUID values
                refs = ET.SubElement(topic_elem, 'ReferenceLinks')
                for entity in entities:
                    ref = ET.SubElement(refs, 'ReferenceLink')
                    ref.text = guid  # The duplicate GUID

                # BimSnippet - link to IFC file
                snippet = ET.SubElement(topic_elem, 'BimSnippet', SnippetType='IfcElement')
                snippet_ref = ET.SubElement(snippet, 'Reference')
                snippet_ref.text = file_name
                snippet_type = ET.SubElement(snippet, 'ReferenceSchema')
                snippet_type.text = 'ifc'

                # Write markup.bcf for this topic
                bcf_zip.writestr(
                    f"{topic_folder}markup.bcf",
                    prettify_xml(topic_markup)
                )

                # Create viewpoint with component selection
                viewpoint_guid = str(uuid.uuid4())

                # Create viewpoint reference in markup
                viewpoints = ET.SubElement(topic_markup, 'Viewpoints', Guid=viewpoint_guid)
                vp_elem = ET.SubElement(viewpoints, 'Viewpoint')
                vp_elem.text = f"viewpoint.bcfv"
                vp_title = ET.SubElement(viewpoints, 'ViewpointTitle')
                vp_title.text = f"Duplikate elementer"

                # Update markup.bcf with viewpoint reference
                bcf_zip.writestr(
                    f"{topic_folder}markup.bcf",
                    prettify_xml(topic_markup)
                )

                # Create viewpoint.bcfv file with component selection
                viewpoint_root = ET.Element('VisualizationInfo', Guid=viewpoint_guid)

                # Add components section with selection
                components = ET.SubElement(viewpoint_root, 'Components')

                # Add selection - all entities with duplicate GUID
                # Solibri handles duplicate GUIDs by appending ".XXXXXX" (6 digits) to duplicates
                # So if GUID is "abc123", duplicates become "abc123.000001", "abc123.000002", etc.
                # We include the base GUID and numbered variants
                selection = ET.SubElement(components, 'Selection')

                # Add base GUID (first occurrence)
                component = ET.SubElement(selection, 'Component')
                component.set('IfcGuid', guid)

                # Add variants with .XXXXXX suffix for each duplicate
                for idx in range(1, len(entities)):
                    component = ET.SubElement(selection, 'Component')
                    component.set('IfcGuid', f"{guid}.{idx:06d}")

                # Visibility - hide everything except selected
                visibility = ET.SubElement(components, 'Visibility', DefaultVisibility='false')
                exceptions = ET.SubElement(visibility, 'Exceptions')

                # Base GUID
                component = ET.SubElement(exceptions, 'Component')
                component.set('IfcGuid', guid)

                # Variants
                for idx in range(1, len(entities)):
                    component = ET.SubElement(exceptions, 'Component')
                    component.set('IfcGuid', f"{guid}.{idx:06d}")

                # Coloring to highlight duplicates in red
                coloring = ET.SubElement(components, 'Coloring')
                color = ET.SubElement(coloring, 'Color', Color='FF0000')  # Red color

                # Base GUID
                component = ET.SubElement(color, 'Component')
                component.set('IfcGuid', guid)

                # Variants
                for idx in range(1, len(entities)):
                    component = ET.SubElement(color, 'Component')
                    component.set('IfcGuid', f"{guid}.{idx:06d}")

                # Write viewpoint file
                bcf_zip.writestr(
                    f"{topic_folder}viewpoint.bcfv",
                    prettify_xml(viewpoint_root)
                )

    bcf_buffer.seek(0)
    return bcf_buffer
