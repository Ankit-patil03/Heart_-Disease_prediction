# Model Artifacts

This folder will contain 5 .pkl files generated when you run the "save model" cells in your `Models.ipynb` notebook:

- `heart_model.pkl` — trained Random Forest classifier
- `scaler.pkl` — StandardScaler fitted on training data
- `feature_list.pkl` — list of 25 features (in correct order)
- `scale_cols.pkl` — list of columns that were scaled
- `column_medians.pkl` — median of every feature (for filling defaults)

**These files are required for the Flask app to run.**

If they are missing, follow the instructions in `save_model_cells.md` to generate them.
