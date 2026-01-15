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

## Agent Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Coordinator Agent                         │
│                  (Orchestrates workflow)                     │
└────────────────────────┬────────────────────────────────────┘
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
python main.py --fields supplier_performance_reporting funder_1_payment_type
```

### Batch Mode

Process multiple fields from a file:

```bash
python main.py --batch-file fields.txt
```

Where `fields.txt` contains:
```
supplier_performance_reporting
funder_1_payment_type
geographical_region
```

### Custom Output Paths

Specify custom output paths for generated SQL:

```bash
python main.py --fields supplier_performance_reporting \
  --output-base ./output/base_model.sql \
  --output-staging ./output/staging_model.sql
```

Output files are saved to the specified paths. Create an `output/` folder to keep generated files organized.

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
  # ... more paths

agents:
  # Enable/disable individual agents
  template_parser:
    enabled: true
    excel_sheet: "Table Fields"  # Worksheet name in template Excel file

  file_writer:
    enabled: true
    backup: true  # Create backups before overwriting
```

## How It Works

### 1. Template Parsing
The **Template Parser Agent** reads the Excel template file and extracts:
- Field name
- Field type (varchar, boolean, etc.)
- Description
- Nullable status
- Uniqueness constraints

### 2. Mapping Analysis
The **Mapping Analyzer Agent** enriches field definitions with:
- Source database, schema, table, and column
- SQL transformation logic
- Mapping rules and notes

### 3. SQL Generation
The **SQL Generator Agent** creates SQL for the base model by:
- Reading existing DBT model
- Generating SELECT statements for new fields
- Using LLM to intelligently insert fields in appropriate locations
- Maintaining proper formatting and comma placement

### 4. Staging SQL Generation
The **Staging Generator Agent** creates SQL for the staging model by:
- Generating field references from the base model
- Inserting into the staging SELECT statement
- Preserving existing staging logic

### 5. Validation
The **Validator Agent** checks:
- **Syntax**: Uses sqlparse to validate SQL structure
- **Logic**: Uses LLM to review for logical errors and best practices

### 6. File Writing
The **File Writer Agent**:
- Creates automatic backups of existing files
- Writes updated SQL to specified paths
- Reports success/failure for each file

## Example Workflow

```bash
$ python main.py --fields supplier_performance_reporting

┌─────────────────────────────────────────────┐
│  Multi-Agent DBT Migration System           │
│  Powered by OpenAI GPT-4                    │
└─────────────────────────────────────────────┘

📋 Loading configuration...
🤖 Initializing multi-agent system...

┌─────────────────────────────────────┐
│ Fields to Process                   │
├─────┬───────────────────────────────┤
│  #  │ Field Name                    │
├─────┼───────────────────────────────┤
│  1  │ supplier_performance_reporting│
└─────┴───────────────────────────────┘

Proceed with migration? [y/n]: y

🚀 Starting migration workflow...

🤖 TemplateParser starting: Parsing template file for field definitions
✅ TemplateParser completed: Parsed 1 field(s) from template

🤖 MappingAnalyzer starting: Analyzing mapping document for transformation rules
✅ MappingAnalyzer completed: Enriched 1 field(s) with mapping data

🤖 SQLGenerator starting: Generating SQL for base DBT model
✅ SQLGenerator completed: Generated SQL for 1 field(s)

🤖 StagingGenerator starting: Generating SQL for staging DBT model
✅ StagingGenerator completed: Generated staging SQL for 1 field(s)

🤖 Validator starting: Validating generated SQL
✅ Validator completed: SQL validation passed

🤖 FileWriter starting: Writing updated SQL to files
✅ FileWriter completed: Wrote 2 file(s)

┌─────────────────────────────────────────┐
│  ✅ Migration completed successfully!   │
│                                         │
│  Processed 1 field(s)                   │
└─────────────────────────────────────────┘
```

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

### Validation Errors
**Solution**: Review the validation output for specific issues. The system will still write files but will show warnings.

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
    "field_names": ["supplier_performance_reporting"],
    "output_base_path": "output_base.sql",
    "output_staging_path": "output_staging.sql"
})

if response.success:
    print("Success!")
else:
    print(f"Failed: {response.message}")
```

## Contributing

This system is designed to be extensible. To add new agents:

1. Inherit from `BaseAgent`
2. Implement the `process()` method
3. Add to `CoordinatorAgent` workflow
4. Update configuration

## License

MIT License - See LICENSE file for details.
