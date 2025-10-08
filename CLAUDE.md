# CLAUDE.md - GUID Duplikat Sjekk

## Project Overview

This is a focused Streamlit application for checking duplicate GlobalIds in IFC files.

**Status:** Prototype/Active Development
**Framework:** Streamlit
**Language:** Norwegian UI, English code

## Key Design Decisions

### Why Streamlit?
- Rapid prototyping (as per Spruce Forge methodology)
- Simple file upload/download
- No need for complex frontend/backend separation
- Easy deployment

### Narrow Focus
This app does ONE thing well: Find duplicate GUIDs in IFC files.

Not in scope:
- IFC validation beyond GlobalIds
- Model viewing
- Editing IFC files
- Authentication/multi-user

## Development Patterns

### File Structure
```
main.py           - Streamlit app (all UI logic)
src/
  pdf_generator.py - PDF generation (pure function)
```

### Code Style
- Norwegian for UI text and variable names in user-facing code
- English for technical code and documentation
- Functions are pure where possible
- Minimal state management

### When to Refactor
This is a prototype. Refactor to FastAPI + Next.js when:
- Multiple users need concurrent access
- Need authentication
- Need API for other tools to integrate
- Performance becomes an issue (>100 files)

## Common Tasks

### Adding a new analysis feature
1. Add function to `main.py`
2. Update UI to display results
3. Update PDF generator if needed

### Modifying the report
Edit `src/pdf_generator.py` - all PDF logic is isolated here

### Testing locally
```bash
streamlit run main.py
```

Upload test IFC files from:
```
C:\Users\edkjo\DC\ACCDocs\Skiplum AS\Skiplum Backup\Project Files\10010 - Slemmestad\1. IFC\
```

## Dependencies

- **ifcopenshell**: IFC file parsing
- **streamlit**: Web framework
- **pandas**: Data manipulation
- **reportlab**: PDF generation

All pinned in `requirements.txt`

## Deployment

Not yet deployed. When ready:
1. Consider Streamlit Cloud (easiest)
2. Or Docker container for internal hosting

## Known Limitations

1. **File Size:** Max 500MB per file (configurable in `.streamlit/config.toml`)
2. **Memory:** Large files (>50MB) may be slow
3. **Concurrent Users:** Not optimized for multiple simultaneous users
4. **Temporary Files:** Creates temp files during processing - cleaned up automatically

## Future Considerations

If this tool becomes critical:
- Graduate to `tools/` directory
- Add proper error handling and logging
- Consider batch processing API
- Add tests (`tests/` directory)
- Consider BCF export for issues

## Norwegian Language Notes

UI text is in Norwegian (bokmål):
- "Fil" = File
- "Duplikater" = Duplicates
- "Sammendrag" = Summary
- "Last opp" = Upload
- "Last ned" = Download

Keep this consistent in any new features.
