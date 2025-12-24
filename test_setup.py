import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

print("--------- KIỂM TRA MÔI TRƯỜNG DATA ANALYSIS ---------")
print(f"✅ Pandas version: {pd.__version__}")
print(f"✅ NumPy version: {np.__version__}")
print(f"✅ Seaborn version: {sns.__version__}")

# Thử tạo một DataFrame và vẽ biểu đồ ảo (không hiện cửa sổ nhưng chạy ngầm ok)
try:
    # Tạo dữ liệu giả lập
    data = {
        'Thang': ['Th1', 'Th2', 'Th3', 'Th4', 'Th5'],
        'DoanhThu': [100, 150, 200, 180, 250]
    }
    df = pd.DataFrame(data)
    
    print("\n✅ DataFrame Test:")
    print(df)
    
    # Test thư viện vẽ hình
    plt.figure(figsize=(5, 3))
    sns.barplot(x='Thang', y='DoanhThu', data=df)
    plt.title("Test Biểu Đồ")
    print("\n✅ Matplotlib & Seaborn: Đã import thành công (Sẵn sàng vẽ biểu đồ)")
    
    print("\n🎉 MÔI TRƯỜNG ĐÃ SẴN SÀNG CHO DATA ANALYSIS!")
    
except Exception as e:
    print(f"\n❌ Có lỗi xảy ra: {e}")