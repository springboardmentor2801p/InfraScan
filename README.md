InfraScan – AI-Powered Crack and Damage Assessment
InfraScan is a web application that uses AI to analyze infrastructure images, detect cracks, manage inspections, and track maintenance activities.
Technologies Used
- Frontend: React, Vite
- Backend: Python, FastAPI
- Database: PostgreSQL
- AI Models: MobileNetV2, YOLO, U-Net
- Deployment: Docker, Nginx
Main Features
- User login with five different roles.
- Infrastructure asset and inspection management.
- Image upload and AI-based damage analysis.
- Crack classification, detection, and segmentation.
- Engineering review and maintenance tracking.
- Dashboards, notifications, and reports.
Datasets 
- Concrete Crack Images: 40,000 images for crack classification.
- RDD2022: Road damage images for detection.
- CrackForest: 155 images for crack segmentation research.
- Crack500 and SDNET2018: Additional EDA datasets.
AI Models
- MobileNetV2: Classifies images as cracked or non-cracked.
- YOLO: Detects and localizes road damage.
- U-Net: Generates crack segmentation masks.
Deployment
The application runs locally using Docker Compose.
- Application: http://127.0.0.1:18080
- API Health: http://127.0.0.1:18080/api/health
- API Docs: http://127.0.0.1:18080/api/docs
Validation Results
- 56 backend tests passed.
- 1 test skipped.
- Five-role frontend checks passed.
- 132 responsive checks reported zero overflow.
- Docker services reported healthy.
