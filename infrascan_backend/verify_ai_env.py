import torch
import torchvision
import ultralytics

print("=" * 60)
print("INFRASCAN AI ENGINE VERIFICATION")
print("=" * 60)
print(f"PyTorch Version       : {torch.__version__}")
print(f"Torchvision Version   : {torchvision.__version__}")
print(f"Ultralytics Version   : {ultralytics.__version__}")
print(f"CUDA Available (GPU)  : {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"Device Name           : {torch.cuda.get_device_name(0)}")
else:
    print("Device Target         : CPU (Accelerated Inference Mode)")
print("=" * 60)