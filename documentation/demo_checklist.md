# Demonstration checklist

1. Show the three member workflow archives and briefly explain each source group.
2. Open the shared data-quality report: 8 rules and rejected records. Explain geolocation aggregation and optional translation gaps.
3. Open Final_Integration.knwf: 19 nodes, reads existing exports; show fact and dimension outputs.
4. Demonstrate the fact grain and three dimension keys. Show 112,639 sales rows and 11 excluded order items.
5. Show all five SQL questions and dashboard. Discuss actual performance comparison without claiming the star schema always wins.
6. Fresh test completed successfully on Rama PC. To reproduce, import the four isolated test archives in numeric order. Reset all nodes, Execute all, check outputs before proceeding. Never run test copies against original project data.
7. Capture actual successful KNIME node screenshots after the fresh run. Screenshots of dashboard and independent report do not prove fresh KNIME execution.

Preparation from the project folder:

    python scripts/prepare_end_to_end.py --output E:\Olist_New_Test

For KNIME versions with an already installed Batch Executor, optional automatic execution: add --knime PATH_TO_KNIMEC_EXE. Current installed KNIME does not support installing it; use the manual sequence. The helper preserves original inputs and creates fresh output directories. The generated manifest maps project-relative paths into temporary machine-local settings. A second PC and native relative filesystem settings still need verification.
