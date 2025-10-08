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

# Import PDF generation
from src.pdf_generator import generate_pdf_report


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

        # Create temporary file path
        temp_path = Path(f"./temp_{file_name}")
        temp_path.write_bytes(file_content)

        # Open IFC file
        ifc_file = ifcopenshell.open(str(temp_path))

        # Clean up temp file
        temp_path.unlink()

    except Exception as e:
        st.error(f"❌ Kunne ikke åpne fil: {e}")
        return None

    # Collect all entities with GlobalIds
    guid_map = defaultdict(list)
    total_entities = 0

    for entity in ifc_file:
        if hasattr(entity, 'GlobalId') and entity.GlobalId:
            guid = entity.GlobalId
            entity_info = {
                'id': entity.id(),
                'type': entity.is_a(),
                'name': getattr(entity, 'Name', None),
                'description': getattr(entity, 'Description', None),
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

        rows.append({
            'GlobalId': guid,
            'Antall': count,
            'Type': entity_type,
            'Navn': entity_name,
            'Beskrivelse': entity_desc,
            'Element-IDer': element_ids,
        })

    return pd.DataFrame(rows)


def main():
    """Hovedfunksjon for Streamlit app."""

    # Page config
    st.set_page_config(
        page_title="GUID Duplikat Sjekk",
        page_icon="🔍",
        layout="wide"
    )

    # Header
    st.title("🔍 GUID Duplikat Sjekk")
    st.markdown("**Analyser IFC-filer for duplikate GlobalIds**")
    st.markdown("---")

    # Sidebar
    with st.sidebar:
        st.header("📋 Om appen")
        st.markdown("""
        Denne appen sjekker IFC-filer for duplikate GlobalIds.

        **Hvordan bruke:**
        1. Last opp en eller flere IFC-filer
        2. Se resultater i tabellen
        3. Last ned PDF-rapport

        **GlobalId krav:**
        - Hver IFC-entitet skal ha unik GlobalId
        - Duplikater kan forårsake problemer i BIM-programvare
        """)

        st.markdown("---")
        st.markdown("**Prosjekt:** 10010 - Slemmestad")
        st.markdown(f"**Dato:** {datetime.now().strftime('%d.%m.%Y')}")

    # File upload
    uploaded_files = st.file_uploader(
        "Last opp IFC-filer",
        type=['ifc'],
        accept_multiple_files=True,
        help="Velg en eller flere IFC-filer for analyse"
    )

    if not uploaded_files:
        st.info("👆 Last opp IFC-filer for å starte analysen")
        return

    # Process files
    st.markdown("## 📊 Analyse")

    all_results = []

    # Progress bar
    progress_bar = st.progress(0)
    status_text = st.empty()

    for idx, uploaded_file in enumerate(uploaded_files):
        status_text.text(f"Analyserer: {uploaded_file.name}")
        progress_bar.progress((idx + 1) / len(uploaded_files))

        result = check_file_for_duplicates(uploaded_file, uploaded_file.name)
        if result:
            all_results.append(result)

    status_text.empty()
    progress_bar.empty()

    # Summary metrics
    st.markdown("### 📈 Sammendrag")

    col1, col2, col3, col4 = st.columns(4)

    total_files = len(all_results)
    files_with_dups = sum(1 for r in all_results if len(r['duplicates']) > 0)
    total_dups = sum(len(r['duplicates']) for r in all_results)
    total_elements = sum(r['total_entities'] for r in all_results)

    col1.metric("Filer analysert", total_files)
    col2.metric("Filer med duplikater", files_with_dups)
    col3.metric("Totalt duplikater", total_dups)
    col4.metric("Totalt elementer", f"{total_elements:,}")

    # Results per file
    st.markdown("### 📁 Resultater per fil")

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

    # Style the dataframe
    def highlight_duplicates(row):
        if row['Status'] == "⚠️ DUPLIKATER":
            return ['background-color: #ffebee'] * len(row)
        return [''] * len(row)

    styled_df = summary_df.style.apply(highlight_duplicates, axis=1)
    st.dataframe(styled_df, use_container_width=True, hide_index=True)

    # Detailed results for files with duplicates
    files_with_duplicates = [r for r in all_results if len(r['duplicates']) > 0]

    if files_with_duplicates:
        st.markdown("---")
        st.markdown("### 🔎 Detaljerte resultater")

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

                # Color code by severity
                def color_severity(row):
                    count = row['Antall']
                    if count >= 6:
                        color = '#ffcdd2'  # Light red
                    elif count >= 4:
                        color = '#ffe0b2'  # Light orange
                    else:
                        color = '#fff9c4'  # Light yellow
                    return [f'background-color: {color}'] * len(row)

                styled = df.style.apply(color_severity, axis=1)

                # Display table
                st.dataframe(styled, use_container_width=True, hide_index=True)

                # Download PDF button
                st.markdown("---")

                if st.button(f"📄 Last ned PDF-rapport", key=f"pdf_{result['file']}"):
                    try:
                        # Generate PDF in memory
                        pdf_buffer = io.BytesIO()
                        generate_pdf_report(result, pdf_buffer)
                        pdf_buffer.seek(0)

                        # Download button
                        st.download_button(
                            label="⬇️ Last ned rapport",
                            data=pdf_buffer,
                            file_name=f"Duplikater_{Path(result['file']).stem}.pdf",
                            mime="application/pdf"
                        )
                        st.success("✅ PDF generert!")
                    except Exception as e:
                        st.error(f"❌ Kunne ikke generere PDF: {e}")

    else:
        st.success("✅ Ingen duplikate GlobalIds funnet i noen av filene!")

    # Export summary as CSV
    if files_with_duplicates:
        st.markdown("---")
        st.markdown("### 💾 Eksporter data")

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
