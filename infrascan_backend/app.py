import spaces
import os
import gradio as gr
import uvicorn
from init_docker_db import initialize_schema, seed_initial_records
from main import app as fastapi_app

try:
    initialize_schema()
    seed_initial_records()
except Exception as e:
    print(f"[STARTUP] DB init notice: {e}")

@spaces.GPU(duration=15)
def warmup_gpu():
    return "InfraScan ZeroGPU Worker Active"

with gr.Blocks(title="InfraScan AI Backend") as demo:
    gr.Markdown("## InfraScan AI Structural Inspection Engine (Active)")
    status_btn = gr.Button("Check Engine")
    status_out = gr.Textbox(label="Status")
    status_btn.click(fn=warmup_gpu, outputs=status_out)

# Trigger Hugging Face's monkey-patched Gradio launch() so ZeroGPU registers @spaces.GPU
demo.launch(server_name="127.0.0.1", server_port=7861, prevent_thread_lock=True, quiet=True)

app = fastapi_app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
