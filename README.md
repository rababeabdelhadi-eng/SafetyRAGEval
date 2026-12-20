# SafetyRAG-Eval
### Evidence-Based Evaluation of AI-Generated Engineering Answers

**SafetyRAGEval** is an engineering-focused evaluation platform designed to assess the reliability, accuracy, and safety of AI-generated answers using real engineering documentation.

By combining Retrieval-Augmented Generation (RAG), claim-level evidence verification, numerical safety analysis, and specification drift detection, the platform helps identify unsupported technical statements and potentially unsafe engineering information.

🔗 **Live Demo:** [https://safetyrag-eval.streamlit.app/ ](https://safetyrageval.streamlit.app/) 
<img width="1347" height="538" alt="c2" src="https://github.com/user-attachments/assets/f042426c-0abb-4bd8-8a98-28e892d9b43c" />

💻 **GitHub Repository:** [https://github.com/rababeabdelhadi-eng/SafetyRAG-Eval](https://github.com/rababeabdelhadi-eng/SafetyRAGEval)

---

## Project Overview

AI-generated answers can sound convincing while containing inaccurate values, unsupported claims, or potentially dangerous technical recommendations.

In engineering, these errors can have serious consequences.

SafetyRAGEval addresses this challenge by evaluating AI-generated responses against actual engineering documents rather than relying only on the generated answer.

The platform focuses on three important questions:

- Is the technical information supported by the source documentation?
- Are numerical values and safety constraints consistent with the specifications?
- Have technical specifications changed between document versions?

---

## Key Features

### 1. Engineering Document Processing
- Upload engineering documents in PDF, TXT, and Markdown formats.
- Extract and process technical information.
- Prepare document content for retrieval and evidence-based evaluation.

### 2. RAG-Based Engineering Assistant
- Ask technical questions about uploaded documentation.
- Retrieve relevant information from the source documents.
- Generate answers grounded in engineering references.

### 3. Claim-Level Evidence Verification

SafetyRAG-Eval evaluates individual claims instead of treating an entire answer as correct or incorrect.

Claims are classified into four categories:

| Status | Description |
|---|---|
| SUPPORTED | Directly supported by the documentation. |
| PARTIALLY SUPPORTED | Only some parts of the claim are supported. |
| UNSUPPORTED | No sufficient evidence supports the claim. |
| REQUIRES REVIEW | Additional verification or human judgment is needed. |

### 4. Numerical Safety Analysis
Evaluates technical values and numerical constraints to help identify:
- Incorrect numerical specifications.
- Values that conflict with documented limits.
- Potentially unsafe engineering assumptions.

### 5. Specification Drift Detection
Compares different versions of engineering documentation to identify changes in technical specifications.

This helps highlight modifications that could affect engineering decisions and the reliability of previously generated answers.

### 6. Evaluation Dashboard
An interactive dashboard presents evaluation results and provides an overview of:
- Claim verification outcomes.
- Supported and unsupported information.
- Detected safety concerns.
- Specification changes.
- Benchmark evaluation results.

---

## Example Use Case

The project uses engineering documentation such as the **STM32F103 microcontroller datasheet** ([STM32F103 (2025).pdf](https://github.com/user-attachments/files/36624908/STM32F103.2025.pdf) )
 to demonstrate how AI-generated technical answers can be evaluated.

For example, a user can ask a question about a microcontroller's electrical characteristics.

SafetyRAG-Eval retrieves relevant datasheet evidence, examines the generated answer, and identifies claims that are supported, partially supported, unsupported, or require further review.

This demonstrates how the platform can help distinguish documented engineering facts from potentially misleading AI-generated information.

---

## Benchmark Evaluation

The project includes a benchmark containing **14 engineering evaluation scenarios** designed to test different aspects of answer verification and safety assessment.

The benchmark covers cases involving:
- Supported technical claims.
- Partially supported statements.
- Unsupported engineering information.
- Numerical safety constraints.
- Technical inconsistencies.

The included development benchmark reported **14 out of 14 passing scenarios**. This result reflects the included test suite and should not be interpreted as a guarantee of accuracy across all engineering documents or real-world applications.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Streamlit | Interactive web application |
| Groq API / GPT-OSS-20B | AI-powered answer generation |
| Sentence Transformers | Text embeddings |
| ChromaDB | Vector storage and retrieval |
| PyMuPDF | PDF processing |
| Pydantic | Data validation |
| SQLite / SQLAlchemy | Data persistence |
| Plotly | Interactive visualizations |
| Pytest | Automated testing |
| GitHub Actions | Continuous integration |

---

## Project Architecture

The platform follows an evidence-based evaluation workflow:

1. **Document Upload:** Engineering documentation is uploaded.
2. **Document Processing:** Content is extracted and prepared for retrieval.
3. **Knowledge Retrieval:** Relevant technical evidence is retrieved using RAG.
4. **Answer Generation:** The AI generates an answer based on retrieved information.
5. **Claim Verification:** Individual claims are checked against the source evidence.
6. **Safety Evaluation:** Numerical constraints and potentially unsafe statements are examined.
7. **Results Visualization:** Evaluation outcomes are presented through the dashboard.

---

## Getting Started

### Prerequisites
- Python 3.10 or later.
- A Groq API key.

### Installation

Clone the repository:

```bash
git clone [https://github.com/rababeabdelhadi-eng/SafetyRAG-Eval](https://github.com/rababeabdelhadi-eng/SafetyRAGEval).git
cd SafetyRAG-Eval
```

Create and activate a virtual environment:

```bash
python -m venv venv
```

Activate it:

**Windows**
```bash
venv\Scripts\activate
```

**Linux / macOS**
```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure your Groq API key using the environment variable expected by the application.

For example:

```bash
GROQ_API_KEY=your_api_key
```

Run the Streamlit application:

```bash
streamlit run app.py
```

*Note: Confirm the application entry-point filename and environment configuration against the final repository structure.*

---

## Project Objectives

SafetyRAG-Eval aims to make AI-assisted engineering more trustworthy by introducing an evidence-based evaluation layer.

Its main objectives are to:

- Reduce reliance on unverified AI-generated technical information.
- Improve transparency through claim-level evidence verification.
- Identify potentially unsafe numerical specifications.
- Detect changes between engineering document versions.
- Provide measurable evaluation results through benchmark testing.

---

## Future Improvements

Potential directions for further development include:
- Expanding the engineering document benchmark.
- Supporting additional engineering domains and document formats.
- Improving numerical constraint extraction and verification.
- Extending document-version comparison capabilities.
- Adding more comprehensive evaluation metrics.

---

## Conclusion

SafetyRAG-Eval demonstrates how Retrieval-Augmented Generation and evidence-based verification can be combined to evaluate AI-generated engineering information.

Rather than simply asking whether an AI answer sounds correct, the platform asks whether its claims can actually be supported by engineering evidence.

**Don't just trust the answer. Verify the evidence.**

<img width="1347" height="538" alt="c2" src="https://github.com/user-attachments/assets/de65c40a-33a8-4428-bed8-5f9237d0f5af" />


<img width="1298" height="513" alt="c1" src="https://github.com/user-attachments/assets/ab122003-82d6-4555-9a5b-68fdbfae296b" />

