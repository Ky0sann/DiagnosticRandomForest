import pandas as pd
import os

def merge_feedback():
    main_path = "data_encoded_fixed.csv"
    feedback_path = "medical_feedback.csv"
    backup_path = "data_encoded_fixed_backup.csv"

    if not os.path.exists(main_path) or not os.path.exists(feedback_path):
        return

    df_main = pd.read_csv(main_path)
    df_feedback = pd.read_csv(feedback_path)

    df_corrected = df_feedback[df_feedback["is_correct"] == False].copy()
    if df_corrected.empty:
        return

    df_corrected["Disease"] = df_corrected["correct_diagnosis"]
    df_corrected = df_corrected.drop(columns=["is_correct", "correct_diagnosis"])

    before_merge_len = len(df_main)

    # 👉 On concatène normalement sans drop_duplicates
    df_combined = pd.concat([df_main, df_corrected], ignore_index=True)

    after_merge_len = len(df_combined)
    added_count = after_merge_len - before_merge_len

    # 🛟 Faire une sauvegarde avant modification
    df_main.to_csv(backup_path, index=False)
    df_combined.to_csv(main_path, index=False)

    print(f"✅ Feedback fusionné : {max(0, added_count)} cas ajoutés.")
