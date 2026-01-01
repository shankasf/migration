# Quick Start Guide

## Setup (5 minutes)

### 1. Set Your OpenAI API Key

Create a `.env` file in the project root:

```bash
OPENAI_API_KEY=sk-your-actual-key-here
```

**Don't have an API key?** Get one from https://platform.openai.com/api-keys

### 2. Install Dependencies (Already Done!)

Dependencies are already installed. If you need to reinstall:

```bash
pip install -r requirements.txt
```

### 3. Test the System

Run the test script to verify everything works:

```bash
python test_system.py
```

This will test the system with the `supplier_performance_reporting` field.

## Usage Examples

### Example 1: Add a Single Field (Interactive)

```bash
python main.py --interactive
```

Then enter the field name when prompted:
```
Field #1: supplier_performance_reporting
Field #2: (press Enter to finish)
```

### Example 2: Add Multiple Fields (Command Line)

```bash
python main.py --fields supplier_performance_reporting funder_1_payment_type
```

### Example 3: Batch Mode (From File)

Create a file `my_fields.txt`:
```
supplier_performance_reporting
funder_1_payment_type
geographical_region
```

Run:
```bash
python main.py --batch-file my_fields.txt
```

### Example 4: Custom Output Locations

```bash
python main.py --fields supplier_performance_reporting \
  --output-base models/base_model.sql \
  --output-staging models/staging_model.sql
```

## What Happens?

When you run the system, it will:

1. **Read the template** (`contractAdditionalInformationtemplate-AI-Input.xlsx`)
   - Finds field definition, type, description

2. **Read the mapping** (`AMS_Maps_AI_Input.xlsx`)
   - Finds source table, column, transformation logic

3. **Generate SQL for base model**
   - Reads existing `AMS_AI_DBT_ADD_INFO-input.txt`
   - Adds new field selections with proper transformations
   - Writes to `AMS_AI_DBT_ADD_INFO-output.txt`

4. **Generate SQL for staging model**
   - Reads existing `AMS_AI_DBT_STG_ADD_INF-input.txt`
   - Adds new field selections referencing base model
   - Writes to `AMS_AI_DBT_STG_ADD_INF-output.txt`

5. **Validate** the generated SQL for syntax and logic errors

6. **Create backups** of any existing output files

## Output Files

After running, you'll have:

- `AMS_AI_DBT_ADD_INFO-output.txt` - Updated base model SQL
- `AMS_AI_DBT_STG_ADD_INF-output.txt` - Updated staging model SQL
- Backup files with timestamps (if files existed before)

## Troubleshooting

### "OPENAI_API_KEY not set"
**Solution**: Create a `.env` file with your API key (see step 1 above)

### "Field 'xyz' not found in template"
**Solution**:
- Check the field name spelling
- Check that it exists in the template Excel file
- Field names are case-insensitive but must match

### "Template file not found"
**Solution**: Make sure the Excel files are in the `reference docs/` folder

### System is slow
**Solution**: Normal! The LLM is analyzing your SQL and generating code. Each field takes 10-30 seconds.

## Tips

1. **Start small**: Test with one field first before running batch mode
2. **Check the output**: Always review the generated SQL before using in production
3. **Keep backups**: The system creates backups automatically, but keep your own too
4. **Field names**: Use the exact field name from the mapping document

## Next Steps

1. Review the generated SQL files
2. Test the SQL in your DBT environment
3. Adjust the configuration in `config/config.yaml` if needed
4. Add more fields as needed

## Need Help?

- Check `README.md` for detailed documentation
- Review the reference documents to understand the data structure
- Look at the example human-written files:
  - `ALM_AI_DBT_ADD_INFO-human.txt`
  - `ALM_AI_DBT_STG_ADD_INF-human.txt`

## Architecture

The system uses 7 specialized AI agents:

1. **Coordinator** - Orchestrates the workflow
2. **Template Parser** - Reads Excel template files
3. **Mapping Analyzer** - Extracts transformation rules
4. **SQL Generator** - Creates base model SQL
5. **Staging Generator** - Creates staging model SQL
6. **Validator** - Checks SQL for errors
7. **File Writer** - Writes output with backups

Each agent is powered by GPT-4 and specializes in its specific task.

---

**Ready to go?** Try running:
```bash
python main.py --fields supplier_performance_reporting
```
