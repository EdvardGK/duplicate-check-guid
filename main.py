"""
GUID Duplikat Sjekk - Streamlit App

En enkel app for å sjekke duplikate GlobalIds i IFC-filer.
"""

import streamlit as st
import ifcopenshell
from collections import defaultdict
from pathlib import Path
import pandas as pd
from datetime import datetime
import io
import tempfile

# Import PDF and BCF generation
from src.pdf_generator import generate_pdf_report
from src.bcf_generator import generate_bcf_file


def check_file_for_duplicates(uploaded_file, file_name):
    """
    Sjekk en IFC-fil for duplikate GlobalIds.

    Args:
        uploaded_file: Streamlit UploadedFile object
        file_name: Navn på filen

    Returns:
        dict: Resultat med duplikater
    """
    try:
        # Read file content
        file_content = uploaded_file.read()

        # Create temporary file with proper suffix
        with tempfile.NamedTemporaryFile(suffix='.ifc', delete=False) as tmp_file:
            tmp_file.write(file_content)
            temp_path = tmp_file.name

        # Open IFC file
        ifc_file = ifcopenshell.open(temp_path)

        # Clean up temp file
        Path(temp_path).unlink()

    except Exception as e:
        st.error(f"❌ Kunne ikke åpne fil: {e}")
        return None

    # Collect all entities with GlobalIds
    guid_map = defaultdict(list)
    total_entities = 0

    for entity in ifc_file:
        if hasattr(entity, 'GlobalId') and entity.GlobalId:
            guid = entity.GlobalId

            # Try to get alternative identifiers
            batid = None
            tag = None

            # Check for BATID in property sets
            if hasattr(entity, 'IsDefinedBy') and entity.IsDefinedBy:
                for definition in entity.IsDefinedBy:
                    if definition.is_a('IfcRelDefinesByProperties'):
                        prop_set = definition.RelatingPropertyDefinition
                        if hasattr(prop_set, 'HasProperties'):
                            for prop in prop_set.HasProperties:
                                if hasattr(prop, 'Name'):
                                    if prop.Name == 'BATID' or prop.Name == 'BatID':
                                        if hasattr(prop, 'NominalValue'):
                                            batid = prop.NominalValue.wrappedValue
                                            break

            # Get Tag attribute (common in Revit exports)
            tag = getattr(entity, 'Tag', None)

            entity_info = {
                'id': entity.id(),
                'type': entity.is_a(),
                'name': getattr(entity, 'Name', None),
                'description': getattr(entity, 'Description', None),
                'batid': batid,
                'tag': tag,
            }
            guid_map[guid].append(entity_info)
            total_entities += 1

    # Find duplicates
    duplicates = {guid: entities for guid, entities in guid_map.items() if len(entities) > 1}

    return {
        'file': file_name,
        'total_entities': total_entities,
        'unique_guids': len(guid_map),
        'duplicates': duplicates,
    }


def create_duplicates_dataframe(duplicates):
    """
    Lag en pandas DataFrame fra duplikat-data.

    Args:
        duplicates: Dictionary med duplikater

    Returns:
        pd.DataFrame: DataFrame klar for visning
    """
    rows = []

    for guid, entities in sorted(duplicates.items(), key=lambda x: len(x[1]), reverse=True):
        count = len(entities)

        # Get element IDs
        element_ids = ', '.join([f"#{e['id']}" for e in entities[:10]])
        if len(entities) > 10:
            element_ids += f" ... (+{len(entities) - 10})"

        # Get type and name
        entity_type = entities[0]['type']
        entity_name = entities[0]['name'] or '-'
        entity_desc = entities[0]['description'] or '-'

        # Get BATID and Tag info
        batids = [e.get('batid') for e in entities if e.get('batid')]
        tags = [e.get('tag') for e in entities if e.get('tag')]

        batid_info = ', '.join(str(b) for b in batids[:5]) if batids else '-'
        if len(batids) > 5:
            batid_info += f" ... (+{len(batids) - 5})"

        tag_info = ', '.join(str(t) for t in tags[:5]) if tags else '-'
        if len(tags) > 5:
            tag_info += f" ... (+{len(tags) - 5})"

        rows.append({
            'GlobalId': guid,
            'Antall': count,
            'Type': entity_type,
            'Navn': entity_name,
            'BATID': batid_info,
            'Tag': tag_info,
            'IFC Step ID': element_ids,
        })

    return pd.DataFrame(rows)


def main():
    """Hovedfunksjon for Streamlit app."""

    # Page config
    st.set_page_config(
        page_title="GUID duplikatsjekk - Skiplum",
        page_icon="🔍",
        layout="wide"
    )

    # Custom CSS for better toggle button styling
    st.markdown("""
        <style>
        /* Style radio buttons as toggle buttons */
        div[role="radiogroup"] {
            gap: 0.5rem;
            display: flex !important;
            flex-direction: row !important;
        }
        /* Unselected buttons: light background with DARK text */
        div[role="radiogroup"] label {
            background-color: #f0f2f6 !important;
            padding: 0.5rem 1rem;
            border-radius: 0.5rem;
            cursor: pointer;
            transition: all 0.2s;
            border: 2px solid transparent;
            flex: 1 1 0 !important;
            min-width: 0 !important;
            text-align: center !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            min-height: 3rem !important;
        }
        div[role="radiogroup"] label p {
            color: #212121 !important;
            margin: 0 !important;
        }
        div[role="radiogroup"] label:hover {
            background-color: #e0e2e6 !important;
        }
        /* Selected button: DARK background with WHITE text */
        div[role="radiogroup"] label:has(input:checked) {
            background-color: #2c3e50 !important;
            border-color: #2c3e50 !important;
        }
        div[role="radiogroup"] label:has(input:checked) p {
            color: white !important;
            font-weight: 600 !important;
        }
        </style>
    """, unsafe_allow_html=True)

    # Compact header
    st.title("🔍 GUID duplikatsjekk")
    st.caption("Laget av Skiplum")

    # Sidebar - compact layout
    with st.sidebar:
        # File upload at top
        uploaded_files = st.file_uploader(
            "📁 Last opp IFC-filer",
            type=['ifc'],
            accept_multiple_files=True,
            help="Velg en eller flere IFC-filer for analyse"
        )

        st.divider()

        # Compact project info
        project_name = st.text_input(
            "📋 Prosjekt",
            value="10010 - Slemmestad",
            help="Endre prosjektnavnet som vises i rapporten"
        )

        st.divider()

        # Compact toggle
        unified_report = st.toggle(
            "⚙️ Samlerapport",
            value=True,
            help="På: Én rapport for alle filer\nAv: Separate rapporter per fil"
        )

        st.divider()

        st.caption("**Om appen:**")
        st.caption("Sjekker IFC-filer for duplikate GlobalIds.")
        st.caption("1. Last opp IFC-filer")
        st.caption("2. Se resultater")
        st.caption("3. Last ned rapport")

    if not uploaded_files:
        st.info("👆 Last opp IFC-filer for å starte analysen")
        return

    # Process files - compact heading
    st.subheader("📊 Analyse")

    # Initialize session state for results if not exists
    if 'analysis_results' not in st.session_state:
        st.session_state.analysis_results = {}

    # Create a unique key for the current set of uploaded files
    current_files_key = tuple(sorted([f.name for f in uploaded_files]))

    # Check if we need to reprocess (files changed)
    needs_processing = (
        'last_files_key' not in st.session_state or
        st.session_state.last_files_key != current_files_key
    )

    if needs_processing:
        # Progress bar
        progress_bar = st.progress(0)
        status_text = st.empty()

        all_results = []

        for idx, uploaded_file in enumerate(uploaded_files):
            status_text.text(f"Analyserer: {uploaded_file.name}")
            progress_bar.progress((idx + 1) / len(uploaded_files))

            result = check_file_for_duplicates(uploaded_file, uploaded_file.name)
            if result:
                all_results.append(result)

        status_text.empty()
        progress_bar.empty()

        # Store results in session state
        st.session_state.analysis_results = {r['file']: r for r in all_results}
        st.session_state.last_files_key = current_files_key

    # Use cached results from session state
    all_results = list(st.session_state.analysis_results.values())

    # Summary metrics - compact
    st.markdown("**📈 Sammendrag**")

    col1, col2, col3, col4 = st.columns(4)

    total_files = len(all_results)
    files_with_dups = sum(1 for r in all_results if len(r['duplicates']) > 0)
    total_dups = sum(len(r['duplicates']) for r in all_results)
    total_elements = sum(r['total_entities'] for r in all_results)

    col1.metric("Filer analysert", total_files)
    col2.metric("Filer med duplikater", files_with_dups)
    col3.metric("Totalt duplikater", total_dups)
    col4.metric("Totalt elementer", f"{total_elements:,}")

    # Results per file - compact
    st.markdown("**📁 Resultater per fil**")

    # Create summary DataFrame
    summary_rows = []
    for result in all_results:
        dup_count = len(result['duplicates'])
        status = "⚠️ DUPLIKATER" if dup_count > 0 else "✅ OK"

        summary_rows.append({
            'Fil': result['file'],
            'Elementer': f"{result['total_entities']:,}",
            'Unike GUIDs': f"{result['unique_guids']:,}",
            'Duplikater': str(dup_count) if dup_count > 0 else '-',
            'Status': status
        })

    summary_df = pd.DataFrame(summary_rows)

    # Style the dataframe with proper contrast
    def highlight_duplicates(row):
        if row['Status'] == "⚠️ DUPLIKATER":
            # Light red background with dark text
            return ['background-color: #ffebee; color: #212121'] * len(row)
        else:
            # Light green background with dark text for passed rows
            return ['background-color: #e8f5e9; color: #212121'] * len(row)

    styled_df = summary_df.style.apply(highlight_duplicates, axis=1)
    st.dataframe(styled_df, use_container_width=True, hide_index=True)

    # Generate PDF report(s) - compact spacing
    st.divider()
    if unified_report:
        # Single unified report for all files
        col1, col2, col3 = st.columns([1, 1, 1])

        with col1:
            generate_btn = st.button("📄 Generer rapport", type="primary", use_container_width=True)

        with col2:
            preview_btn = st.button("👁️ Forhåndsvis rapport", use_container_width=True)

        with col3:
            bcf_btn = st.button("🔧 Generer BCF-fil", use_container_width=True)

        if generate_btn or preview_btn:
            try:
                # Generate PDF in memory
                pdf_buffer = io.BytesIO()
                generate_pdf_report(all_results, pdf_buffer, project_name=project_name)
                pdf_buffer.seek(0)
                pdf_data = pdf_buffer.read()
                pdf_buffer.seek(0)

                if preview_btn:
                    # Preview PDF in browser - compact
                    st.markdown("**📄 Forhåndsvisning**")
                    st.divider()

                    # Try multiple methods for better browser compatibility
                    import base64
                    base64_pdf = base64.b64encode(pdf_data).decode('utf-8')

                    # Method 1: Try embed tag (better compatibility)
                    pdf_display = f'''
                    <embed
                        src="data:application/pdf;base64,{base64_pdf}"
                        type="application/pdf"
                        width="100%"
                        height="800px"
                        style="border: 1px solid #ddd;"
                    />
                    '''
                    st.markdown(pdf_display, unsafe_allow_html=True)

                    st.markdown("---")
                    st.info("💡 Hvis forhåndsvisningen ikke fungerer i nettleseren din, bruk 'Last ned rapport' knappen under.")

                # Always show download button if PDF was generated
                st.download_button(
                    label="⬇️ Last ned rapport",
                    data=pdf_data,
                    file_name=f"Sesjon_rapport_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
                st.success("✅ Sesjon-rapport generert!")
            except Exception as e:
                st.error(f"❌ Kunne ikke generere PDF: {e}")
                import traceback
                st.code(traceback.format_exc())

        if bcf_btn:
            try:
                # Generate BCF file
                bcf_buffer = generate_bcf_file(all_results, project_name=project_name)
                bcf_data = bcf_buffer.read()

                st.download_button(
                    label="⬇️ Last ned BCF-fil",
                    data=bcf_data,
                    file_name=f"Duplikat_GUIDs_{datetime.now().strftime('%Y%m%d_%H%M')}.bcf",
                    mime="application/octet-stream",
                    use_container_width=True
                )
                st.success("✅ BCF-fil generert! Kan åpnes i BIM-verktøy som Revit, Solibri, etc.")
            except Exception as e:
                st.error(f"❌ Kunne ikke generere BCF: {e}")
                import traceback
                st.code(traceback.format_exc())

    # Detailed results for files with duplicates
    files_with_duplicates = [r for r in all_results if len(r['duplicates']) > 0]

    if files_with_duplicates:
        st.divider()
        st.markdown("**🔎 Detaljerte resultater**")

        # Tabs for each file with duplicates
        tabs = st.tabs([r['file'] for r in files_with_duplicates])

        for tab, result in zip(tabs, files_with_duplicates):
            with tab:
                # File metrics
                col1, col2, col3 = st.columns(3)

                dup_count = len(result['duplicates'])
                affected = sum(len(entities) for entities in result['duplicates'].values())

                col1.metric("Duplikate GUIDs", dup_count)
                col2.metric("Berørte elementer", affected)
                col3.metric("Totalt elementer", f"{result['total_entities']:,}")

                st.markdown("---")

                # Create DataFrame for duplicates
                df = create_duplicates_dataframe(result['duplicates'])

                # Color code by severity with dark text
                def color_severity(row):
                    count = row['Antall']
                    if count >= 6:
                        color = '#ffcdd2'  # Light red
                    elif count >= 4:
                        color = '#ffe0b2'  # Light orange
                    else:
                        color = '#fff9c4'  # Light yellow
                    return [f'background-color: {color}; color: #212121'] * len(row)

                styled = df.style.apply(color_severity, axis=1)

                # Display table
                st.dataframe(styled, use_container_width=True, hide_index=True)

                # Individual PDF if not unified
                if not unified_report:
                    st.markdown("---")

                    col1, col2, col3 = st.columns([1, 1, 1])

                    with col1:
                        gen_btn = st.button(f"📄 Generer rapport", key=f"pdf_{result['file']}", use_container_width=True)

                    with col2:
                        prev_btn = st.button(f"👁️ Forhåndsvis", key=f"preview_{result['file']}", use_container_width=True)

                    with col3:
                        bcf_file_btn = st.button(f"🔧 BCF-fil", key=f"bcf_{result['file']}", use_container_width=True)

                    if gen_btn or prev_btn:
                        try:
                            # Generate PDF for single file (wrap in list)
                            pdf_buffer = io.BytesIO()
                            generate_pdf_report([result], pdf_buffer, project_name=project_name)
                            pdf_buffer.seek(0)
                            pdf_data = pdf_buffer.read()
                            pdf_buffer.seek(0)

                            if prev_btn:
                                # Preview PDF
                                st.markdown("#### 📄 Forhåndsvisning")
                                import base64
                                base64_pdf = base64.b64encode(pdf_data).decode('utf-8')
                                pdf_display = f'''
                                <embed
                                    src="data:application/pdf;base64,{base64_pdf}"
                                    type="application/pdf"
                                    width="100%"
                                    height="600px"
                                    style="border: 1px solid #ddd;"
                                />
                                '''
                                st.markdown(pdf_display, unsafe_allow_html=True)
                                st.markdown("---")
                                st.info("💡 Hvis forhåndsvisningen ikke fungerer, bruk 'Last ned' knappen under.")

                            # Download button
                            st.download_button(
                                label="⬇️ Last ned fil-rapport",
                                data=pdf_data,
                                file_name=f"Duplikater_{Path(result['file']).stem}.pdf",
                                mime="application/pdf",
                                key=f"download_{result['file']}",
                                use_container_width=True
                            )
                            st.success("✅ Fil-rapport generert!")
                        except Exception as e:
                            st.error(f"❌ Kunne ikke generere PDF: {e}")
                            import traceback
                            st.code(traceback.format_exc())

                    if bcf_file_btn:
                        try:
                            # Generate BCF for single file
                            bcf_buffer = generate_bcf_file([result], project_name=project_name)
                            bcf_data = bcf_buffer.read()

                            st.download_button(
                                label="⬇️ Last ned BCF-fil",
                                data=bcf_data,
                                file_name=f"Duplikater_{Path(result['file']).stem}.bcf",
                                mime="application/octet-stream",
                                key=f"download_bcf_{result['file']}",
                                use_container_width=True
                            )
                            st.success("✅ BCF-fil generert!")
                        except Exception as e:
                            st.error(f"❌ Kunne ikke generere BCF: {e}")
                            import traceback
                            st.code(traceback.format_exc())

    else:
        st.success("✅ Ingen duplikate GlobalIds funnet i noen av filene!")

    # Export summary as CSV - compact
    if files_with_duplicates:
        st.divider()
        st.markdown("**💾 Eksporter data**")

        # Combine all duplicates into one CSV
        all_dups = []
        for result in files_with_duplicates:
            df = create_duplicates_dataframe(result['duplicates'])
            df.insert(0, 'Fil', result['file'])
            all_dups.append(df)

        combined_df = pd.concat(all_dups, ignore_index=True)

        csv = combined_df.to_csv(index=False)
        st.download_button(
            label="📊 Last ned CSV (alle duplikater)",
            data=csv,
            file_name=f"duplikate_guids_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )


if __name__ == "__main__":
    main()
