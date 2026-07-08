import pandas as pd

# Load CSV files
teachers_df = pd.read_csv("data/teachers.csv")
classes_df = pd.read_csv("data/classes.csv")

# Display the contents
print("📋 Teachers Data:")
print(teachers_df)

print("\n📚 Classes Data:")
print(classes_df)