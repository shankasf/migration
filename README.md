# Multi-Agent DBT Migration System

An intelligent multi-agent system powered by OpenAI GPT-4 that automatically generates SQL code for DBT data migration tasks.

## Overview

This system uses multiple specialized AI agents to:
1. Parse Excel template files to understand field requirements
2. Analyze mapping documents to extract transformation rules
3. Generate SQL for base DBT models
4. Generate SQL for staging DBT models
5. Validate generated SQL for syntax and logic errors
6. Write updated SQL to files with automatic backups

---

## How the Agents Work (Simple Explanation)

### For Non-Technical Users

Think of this system like a **team of specialized office workers**, each with a specific job:

```
📋 COORDINATOR (The Manager)
    │
    │   "I need to add a new field called 'division'"
    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│  📑 TEMPLATE PARSER        "Let me check the requirements..."   │
│     (The Requirements      Reads the Excel file to understand   │
│      Analyst)              what the field should look like      │
│                                                                 │
│         ▼                                                       │
│                                                                 │
│  🗺️ MAPPING ANALYZER       "Now let me find where the data      │
│     (The Data Detective)   comes from..."                       │
│                            Finds the source table and column    │
│                                                                 │
│         ▼                                                       │
│                                                                 │
│  ⚙️ SQL GENERATOR          "I'll write the code for the main    │
│     (The Code Writer)      database model..."                   │
│                            Creates: sc.transitionalfunder       │
│                                     as division                 │
│                                                                 │
│         ▼                                                       │
│                                                                 │
│  📊 STAGING GENERATOR      "Now I'll add it to the staging      │
│     (The Code Adapter)     model too..."                        │
│                            Creates: ai.division division        │
│                                                                 │
│         ▼                                                       │
│                                                                 │
│  ✅ VALIDATOR              "Let me check if everything is       │
│     (The Quality           correct..."                          │
│      Checker)              Verifies syntax and logic            │
│                                                                 │
│         ▼                                                       │
│                                                                 │
│  💾 FILE WRITER            "All good! Saving the files..."      │
│     (The Secretary)        Saves output with backups            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**In simple terms:**
1. You tell the system what field you want to add (e.g., "division")
2. The system reads your Excel files to understand the requirements
3. AI automatically writes the SQL code
4. The code is checked for errors
5. Files are saved with backups

### For Technical Users

The system implements a **multi-agent architecture** where each agent is responsible for a specific task in the data pipeline:

```
┌─────────────────────────────────────────────────────────────────┐
│                    Coordinator Agent                             │
│                  (Orchestrates workflow)                         │
└────────────────────────┬────────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
        ▼                ▼                ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  Template    │  │   Mapping    │  │     SQL      │
│   Parser     │─▶│   Analyzer   │─▶│  Generator   │
└──────────────┘  └──────────────┘  └──────────────┘
                                             │
                                             ▼
                                    ┌──────────────┐
                                    │   Staging    │
                                    │  Generator   │
                                    └──────┬───────┘
                                           │
                                           ▼
                                    ┌──────────────┐
                                    │  Validator   │
                                    └──────┬───────┘
                                           │
                                           ▼
                                    ┌──────────────┐
                                    │ File Writer  │
                                    └──────────────┘
```

**Data Flow:**
```
Excel Template ──┐
                 ├──▶ Field Definition ──▶ SQL Generation ──▶ Validation ──▶ Output Files
Mapping Excel ───┘
```

**Agent Responsibilities:**

| Agent | Input | Output | Technology |
|-------|-------|--------|------------|
| Template Parser | Excel file | Field definitions (name, type, constraints) | pandas, openpyxl |
| Mapping Analyzer | Excel file + Field definitions | Enriched fields with source info | pandas |
| SQL Generator | Field info + Existing SQL | Updated base model SQL | OpenAI GPT-4 |
| Staging Generator | Field info + Existing SQL | Updated staging model SQL | OpenAI GPT-4 |
| Validator | Generated SQL | Validation results | sqlparse + GPT-4 |
| File Writer | Validated SQL | Output files | Python I/O |

---

## Installation

1. **Install Python dependencies:**
```bash
pip install -r requirements.txt
```

2. **Set up environment variables:**
```bash
cp .env.example .env
# Edit .env and add your OpenAI API key
```

3. **Configure the system:**
Edit `config/config.yaml` to customize paths and agent settings.

## Usage

### Interactive Mode

Run the system interactively to add fields one at a time:

```bash
python main.py --interactive
```

### Command Line Mode

Add specific fields via command line:

```bash
python main.py --fields division
```

### Batch Mode

Process multiple fields from a file:

```bash
python main.py --batch-file fields.txt
```

### Custom Output Paths

Specify custom output paths for generated SQL:

```bash
python main.py --fields division \
  --output-base ./output/base_model.sql \
  --output-staging ./output/staging_model.sql
```

### Windows Users

Set UTF-8 encoding before running:
```bash
export PYTHONUTF8=1
python main.py --fields division
```

---

## Configuration

### config/config.yaml

Key configuration options:

```yaml
openai:
  model: "gpt-4-turbo-2024-04-09"  # OpenAI model to use
  temperature: 0.1                  # Lower = more deterministic
  max_tokens: 4000                  # Max response length

paths:
  reference_docs: "./reference docs"
  template_file: "./reference docs/contractAdditionalInformationtemplate-AI-Input.xlsx"
  mapping_file: "./reference docs/AMS_Maps_AI_Input.xlsx"

agents:
  template_parser:
    enabled: true
    excel_sheet: "Table Fields"  # Worksheet name in template Excel file

  file_writer:
    enabled: true
    backup: true  # Create backups before overwriting
```

---

## Detailed Agent Workflow

### Step 1: Template Parsing
The **Template Parser Agent** reads the Excel template file and extracts:
- Field name (e.g., `division`)
- Field type (e.g., `varchar(2000)`)
- Description
- Nullable status
- Uniqueness constraints

### Step 2: Mapping Analysis
The **Mapping Analyzer Agent** enriches field definitions with:
- Source database, schema, table, and column
- SQL transformation logic
- Mapping rules and notes

**Example:** For field `division`:
- Source Table: `CM_CONTRACT` → DBT model `sys_contract` (alias: `sc`)
- Source Column: `TRANSITIONALFUNDER`

### Step 3: SQL Generation
The **SQL Generator Agent** creates SQL for the base model by:
- Reading existing DBT model
- Generating SELECT statements for new fields
- Using LLM to intelligently insert fields in appropriate locations
- Maintaining proper formatting and comma placement

**Generated SQL:**
```sql
sc.transitionalfunder as division,
```

### Step 4: Staging SQL Generation
The **Staging Generator Agent** creates SQL for the staging model by:
- Generating field references from the base model
- Inserting into the staging SELECT statement
- Preserving existing staging logic

**Generated SQL:**
```sql
,ai.division division
```

### Step 5: Validation
The **Validator Agent** checks:
- **Syntax**: Uses sqlparse to validate SQL structure
- **Logic**: Uses LLM to review for logical errors and best practices
- **References**: Ensures all table aliases are valid

### Step 6: File Writing
The **File Writer Agent**:
- Creates automatic backups of existing files
- Writes updated SQL to specified paths
- Reports success/failure for each file

---

## Example Output

**Base Model (AMS_AI_DBT_ADD_INFO-output.txt):**
```sql
select
sc.contractid,
sc.version,
mdc.division_description,
sc.transitionalfunder as division,  -- NEW FIELD ADDED
mgr.name mgr_name,
...
```

**Staging Model (AMS_AI_DBT_STG_ADD_INF-output.txt):**
```sql
select
    concat(ai.contractid,'-',ai.version) internalreference
   ,ai.division division  -- NEW FIELD ADDED
   ,ai.division_description funder_1_division
...
```

---

## File Structure

```
migration/
├── main.py                          # Main entry point
├── requirements.txt                 # Python dependencies
├── .env.example                     # Environment variables template
├── .env                             # Your API key (not in git)
├── config/
│   └── config.yaml                  # System configuration
├── output/                          # Generated SQL files (not in git)
├── agents/
│   ├── base_agent.py               # Base agent class
│   ├── coordinator_agent.py        # Workflow orchestrator
│   ├── template_parser_agent.py    # Template parser
│   ├── mapping_analyzer_agent.py   # Mapping analyzer
│   ├── sql_generator_agent.py      # SQL generator
│   ├── staging_generator_agent.py  # Staging SQL generator
│   ├── validator_agent.py          # SQL validator
│   └── file_writer_agent.py        # File writer
├── utils/
│   ├── models.py                    # Data models
│   ├── config_loader.py            # Configuration loader
│   └── logger.py                    # Logger utility
└── reference docs/
    ├── contractAdditionalInformationtemplate-AI-Input.xlsx
    ├── AMS_Maps_AI_Input.xlsx
    ├── AMS_AI_DBT_ADD_INFO-input.txt
    ├── AMS_AI_DBT_STG_ADD_INF-input.txt
    ├── ALM_AI_DBT_ADD_INFO-human.txt
    └── ALM_AI_DBT_STG_ADD_INF-human.txt
```

---

## Troubleshooting

### Windows Unicode Error
```
UnicodeEncodeError: 'charmap' codec can't encode character
```
**Solution**: Set UTF-8 encoding before running:
```bash
export PYTHONUTF8=1
python main.py --fields division
```

### API Key Error
```
❌ Error: OPENAI_API_KEY not set
```
**Solution**: Set your OpenAI API key in `.env` file or as environment variable.

### Max Tokens Error
```
max_tokens is too large: 8000
```
**Solution**: The system uses max_tokens=4000 which is compatible with GPT-4. If you encounter this error, check that the agent files have not been modified.

### Template/Mapping File Not Found
**Solution**: Ensure file paths in `config/config.yaml` are correct and files exist.

### Field Not Found
**Solution**: Check that the field name matches exactly (case-insensitive) with the template/mapping files.

### Invalid Table Reference (e.g., CM_CONTRACT)
**Solution**: The system should map source table names to DBT model aliases. If you see raw table names like `CM_CONTRACT`, the mapping needs correction. The correct alias is `sc` for `sys_contract`.

---

## Future Improvements

### Short-term Improvements

| Improvement | Description | Benefit |
|-------------|-------------|---------|
| **Better Table Alias Mapping** | Create a lookup table mapping source tables (CM_CONTRACT) to DBT aliases (sc) | Eliminates manual corrections |
| **Automated Testing** | Add unit tests for each agent | Catch errors before production |
| **Retry Logic** | Implement automatic retries for failed LLM calls | More reliable execution |
| **Progress Bar** | Add visual progress indicator for batch processing | Better user experience |

### Medium-term Improvements

| Improvement | Description | Benefit |
|-------------|-------------|---------|
| **Caching** | Cache parsed Excel files to avoid re-reading | Faster repeated runs |
| **Parallel Processing** | Process multiple fields simultaneously | Reduced processing time |
| **Rollback Support** | Automatic rollback if validation fails | Safer deployments |
| **Web Interface** | Create a simple web UI for non-technical users | Easier access |
| **Diff Preview** | Show changes before writing files | Better control |

### Long-term Improvements

| Improvement | Description | Benefit |
|-------------|-------------|---------|
| **Self-Learning** | Learn from validation corrections to improve future generations | Continuous improvement |
| **Multiple LLM Support** | Support Claude, Gemini, local models | Flexibility and cost control |
| **Database Integration** | Connect directly to source databases for schema validation | Eliminate mapping errors |
| **CI/CD Integration** | GitHub Actions for automated migration workflows | DevOps integration |
| **Version Control** | Track all generated SQL changes with git integration | Audit trail |
| **Custom Transformations** | Support complex SQL transformations via templates | Handle edge cases |

### Architecture Improvements

```
Current:  Sequential Agent Processing
          Agent1 → Agent2 → Agent3 → Agent4 → Agent5 → Agent6

Future:   Parallel Agent Processing with Event-Driven Architecture

          ┌─────────────┐
          │   Message   │
          │    Queue    │
          └──────┬──────┘
                 │
    ┌────────────┼────────────┐
    │            │            │
    ▼            ▼            ▼
┌───────┐   ┌───────┐   ┌───────┐
│Agent 1│   │Agent 2│   │Agent 3│  (Parallel Processing)
└───────┘   └───────┘   └───────┘
```

---

## Advanced Usage

### Custom Agent Configuration

Disable specific agents by editing `config/config.yaml`:

```yaml
agents:
  validator:
    enabled: false  # Skip validation
```

### Programmatic Usage

```python
from openai import OpenAI
from utils.config_loader import ConfigLoader
from utils.logger import AgentLogger
from agents.coordinator_agent import CoordinatorAgent

# Initialize
client = OpenAI(api_key="your-key")
config = ConfigLoader("config/config.yaml")
logger = AgentLogger()

coordinator = CoordinatorAgent(client, config, logger)

# Process fields
response = coordinator.process({
    "field_names": ["division"],
    "output_base_path": "output/base_model.sql",
    "output_staging_path": "output/staging_model.sql"
})

if response.success:
    print("Success!")
else:
    print(f"Failed: {response.message}")
```

---

## Contributing

This system is designed to be extensible. To add new agents:

1. Inherit from `BaseAgent`
2. Implement the `process()` method
3. Add to `CoordinatorAgent` workflow
4. Update configuration

---

## License

MIT License - See LICENSE file for details.
