
# Music Store Customer Support Multi-Agent System

## 🎵 Project Overview
This project involves building a **Customer Support Multi-Agent System** for a digital music store using **Python**, **LangChain**, and **LangGraph**. The system simulates a real-world customer support workflow by orchestrating multiple specialized agents to handle specific queries regarding music catalogs and invoice history.

The system features a modular architecture with separate files for verification, memory, agents, and orchestration, all tied together in a Jupyter Notebook.

## 🚀 Key Features

### 1. Multi-Agent Architecture
The system is controlled by a **Supervisor Agent** (defined in `supervisor.py`) that routes user queries to the appropriate sub-agent located in the `agents/` directory:
*   **Music Catalog Sub-Agent:** Handles queries related to music discovery, recommendations, and searching for albums, tracks, or genres.
*   **Invoice Information Sub-Agent:** Handles sensitive queries regarding past purchases and invoice details.

### 2. Customer Verification & Security
*   Handled by `verification.py`.
*   Before processing sensitive requests, the system verifies the customer's identity (Customer ID, Email, or Phone).
*   **Human-in-the-Loop:** If identification fails, the workflow interrupts to request correct credentials.

### 3. Long-Term Memory
*   Managed via `memory.py`.
*   Stores user preferences (e.g., favorite bands) to personalize future recommendations.

### 4. Database Integration
*   The system connects to `chinook.db`, a SQLite database containing the store's data.
*   Connection and setup logic are handled in `db_utils.py`.

---

## 📂 Project Structure

Here is the breakdown of the files and folders in the project:

```text
├── agents/                       # Contains specialized agent implementations (Music & Invoice agents)
├── venv/                         # Python virtual environment
├── chinook.db                    # SQLite database file containing Music Store data
├── db_utils.py                   # Utilities for database connection and initialization
├── inspect_db.py                 # Script to inspect database tables and schema
├── memory.py                     # Logic for handling long-term memory (user preferences)
├── music_store_orchestration.ipynb # Main entry point: Orchestrates the graph and runs the system
├── Music store video.mp4         # Recorded video demo of the running project
├── requirements.txt              # List of Python dependencies
├── state_schema.py               # Defines the LangGraph State Schema (TypedDict)
├── supervisor.py                 # Logic for the Supervisor Agent (routing)
└── verification.py               # Logic for customer identity verification
```

---

## ⚙️ Setup & Installation

1.  **Environment Setup:**
    It is recommended to use the provided virtual environment or create a new one.
    ```bash
    # If creating a new one
    python -m venv venv
    
    # Activate on Windows
    .\venv\Scripts\activate
    # Activate on Mac/Linux
    source venv/bin/activate
    ```

2.  **Install Dependencies:**
    Install the required libraries using the `requirements.txt` file provided in the root directory.
    ```bash
    pip install -r requirements.txt
    ```

3.  **Database Initialization:**
    Ensure `chinook.db` is present. If not, the `db_utils.py` script typically handles the download and initialization of the database.

4.  **Run the Project:**
    Open the main orchestration notebook to run the multi-agent system:
    ```bash
    jupyter notebook music_store_orchestration.ipynb
    ```
    Execute the cells to build the graph and start the interactive session.

---

## 📋 State Schema
The state definitions are located in `state_schema.py`. The graph tracks:
*   `customer_id`: Current authenticated user.
*   `messages`: Conversation history.
*   `loaded_memory`: User preferences loaded from long-term storage.

---

## 🧪 Usage & Test Scenarios

Once the notebook is running, you can interact with the system using the following test cases:

### Scenario 1: Providing Customer Information
*   **Input:** "My phone number is +55 (12) 3923-5555. How much was my most recent purchase?"
*   **Process:** `verification.py` verifies the user -> `supervisor.py` routes to Invoice Agent -> System retrieves data from `chinook.db`.

### Scenario 2: Missing Customer Information
*   **Input:** "How much was my most recent purchase?"
*   **Process:** System detects missing ID -> Triggers Human-in-the-Loop -> Asks for credentials.

### Scenario 3: Music Discovery
*   **Input:** "What albums do you have by the Rolling Stones?"
*   **Process:** Supervisor routes to Music Agent (in `agents/`) -> Returns catalog data.