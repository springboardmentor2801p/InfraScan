
// import { useEffect, useRef, useState } from "react";
// import { Link } from "react-router-dom";
// import {
//   LayoutDashboard,
//   Building2,
//   Upload,
//   History,
//   LogOut,
//   CheckCircle2,
//   X,
//   FileImage,
//   MapPin,
//   ArrowRight,
//   AlertCircle,
//   ShieldCheck,
//   Image as ImageIcon,
// } from "lucide-react";
// import api from "../api/api";
// import "../index.css";

// export default function ImageUpload() {
//   const [profile, setProfile] = useState(null);
//   const [assets, setAssets] = useState([]);
//   const [assetId, setAssetId] = useState("");
//   const [file, setFile] = useState(null);
//   const [previewUrl, setPreviewUrl] = useState("");
//   const [loading, setLoading] = useState(true);
//   const [uploading, setUploading] = useState(false);
//   const [error, setError] = useState("");
//   const [result, setResult] = useState(null);

//   const fileInputRef = useRef(null);

//   useEffect(() => {
//     async function loadData() {
//       try {
//         const [profileResponse, assetsResponse] = await Promise.all([
//           api.get("/auth/me"),
//           api.get("/assets"),
//         ]);

//         setProfile(profileResponse.data);
//         setAssets(assetsResponse.data);
//       } catch (err) {
//         setError(
//           err.response?.data?.detail || "Unable to load the upload page."
//         );
//       } finally {
//         setLoading(false);
//       }
//     }

//     loadData();
//   }, []);

//   useEffect(() => {
//     if (!file) {
//       setPreviewUrl("");
//       return;
//     }

//     const objectUrl = URL.createObjectURL(file);
//     setPreviewUrl(objectUrl);

//     return () => URL.revokeObjectURL(objectUrl);
//   }, [file]);

//   function signOut() {
//     localStorage.removeItem("infrascan_token");
//     window.location.href = "/login";
//   }

//   function handleFileChange(event) {
//     const selected = event.target.files?.[0];

//     setError("");
//     setResult(null);

//     if (!selected) return;

//     if (!["image/jpeg", "image/png"].includes(selected.type)) {
//       setFile(null);
//       setError("Only JPG and PNG images are supported.");
//       event.target.value = "";
//       return;
//     }

//     if (selected.size > 10 * 1024 * 1024) {
//       setFile(null);
//       setError("The image must be 10 MB or smaller.");
//       event.target.value = "";
//       return;
//     }

//     setFile(selected);
//   }

//   function clearFile() {
//     setFile(null);
//     setResult(null);

//     if (fileInputRef.current) {
//       fileInputRef.current.value = "";
//     }
//   }

//   async function handleUpload(event) {
//     event.preventDefault();
//     setError("");
//     setResult(null);

//     if (!assetId || !file) {
//       setError("Select an infrastructure asset and an image first.");
//       return;
//     }

//     const formData = new FormData();
//     formData.append("asset_id", assetId);
//     formData.append("file", file);

//     setUploading(true);

//     try {
//       const response = await api.post("/images/upload", formData);

//       setResult(response.data);
//       setFile(null);

//       if (fileInputRef.current) {
//         fileInputRef.current.value = "";
//       }
//     } catch (err) {
//       setError(
//         err.response?.data?.detail || "Upload failed. Please try again."
//       );
//     } finally {
//       setUploading(false);
//     }
//   }

//   const selectedAsset = assets.find(
//     (asset) => String(asset.id) === String(assetId)
//   );

//   return (
//     <div className="dashboard-layout">
//       <AppSidebar onLogout={logout} />

//       <main className="dashboard-main">
//         <div className="page-container image-upload-page">
//           <header className="upload-page-header">
//             <div>
//               <p className="page-eyebrow">INSPECTION WORKSPACE</p>
//               <h1 className="page-heading">Upload Infrastructure Image</h1>
//               <p className="page-description">
//                 Upload an infrastructure image and link it to an existing
//                 asset for inspection.
//               </p>
//             </div>

//             <Link to="/history" className="secondary-button">
//               <History size={16} />
//               View History
//             </Link>
//           </header>

//           {error && (
//             <div className="upload-alert upload-alert-error" role="alert">
//               <AlertCircle size={19} />
//               <span>{error}</span>
//               <button
//                 type="button"
//                 onClick={() => setError("")}
//                 aria-label="Dismiss error"
//               >
//                 <X size={16} />
//               </button>
//             </div>
//           )}

//           {result && (
//             <div className="upload-alert upload-alert-success" role="status">
//               <CheckCircle2 size={22} />

//               <div>
//                 <strong>Image uploaded successfully</strong>
//                 <p>
//                   Your image has been preprocessed and saved.
//                   {result.processed_width && result.processed_height && (
//                     <>
//                       {" "}
//                       Processed dimensions: {result.processed_width} Ã—{" "}
//                       {result.processed_height} pixels.
//                     </>
//                   )}
//                 </p>

//                 <Link to="/history">
//                   View inspection history <ArrowRight size={15} />
//                 </Link>
//               </div>
//             </div>
//           )}

//           <div className="upload-workspace">
//             <section className="content-panel upload-form-panel">
//               <div className="upload-section-heading">
//                 <div className="upload-heading-icon">
//                   <FileImage size={20} />
//                 </div>

//                 <div>
//                   <h2>Image Details</h2>
//                   <p>Select an asset and choose the image to upload.</p>
//                 </div>
//               </div>

//               {loading ? (
//                 <div className="history-message">Loading assets...</div>
//               ) : assets.length === 0 ? (
//                 <div className="upload-no-assets">
//                   <Building2 size={30} />
//                   <h3>No infrastructure assets found</h3>
//                   <p>
//                     Add an asset before uploading an inspection image.
//                   </p>
//                   <Link to="/assets" className="primary-button">
//                     Manage Assets
//                   </Link>
//                 </div>
//               ) : (
//                 <form onSubmit={handleUpload} className="upload-form">
//                   <div className="upload-field">
//                     <label htmlFor="asset-select">
//                       Infrastructure Asset <span>*</span>
//                     </label>

//                     <select
//                       id="asset-select"
//                       className="form-control"
//                       required
//                       value={assetId}
//                       onChange={(event) => {
//                         setAssetId(event.target.value);
//                         setResult(null);
//                       }}
//                     >
//                       <option value="">Select an infrastructure asset</option>

//                       {assets.map((asset) => (
//                         <option key={asset.id} value={asset.id}>
//                           {asset.name}
//                         </option>
//                       ))}
//                     </select>

//                     {selectedAsset && (
//                       <div className="selected-asset-info">
//                         <MapPin size={16} />
//                         <span>{selectedAsset.location}</span>
//                         <span className="asset-type-badge">
//                           {selectedAsset.type}
//                         </span>
//                       </div>
//                     )}
//                   </div>

//                   <div className="upload-field">
//                     <label htmlFor="infrascan-image-file">
//                       Infrastructure Image <span>*</span>
//                     </label>

//                     <input
//                       ref={fileInputRef}
//                       id="infrascan-image-file"
//                       type="file"
//                       accept=".jpg,.jpeg,.png,image/jpeg,image/png"
//                       onChange={handleFileChange}
//                       hidden
//                     />

//                     {!file ? (
//                       <label
//                         className="upload-dropzone"
//                         htmlFor="infrascan-image-file"
//                       >
//                         <div className="dropzone-icon">
//                           <Upload size={25} />
//                         </div>

//                         <strong>Choose an image to upload</strong>
//                         <span>Browse JPG or PNG files on your computer</span>
//                         <span className="upload-file-limit">
//                           Maximum file size: 10 MB
//                         </span>
//                       </label>
//                     ) : (
//                       <div className="selected-file-card">
//                         <div className="selected-file-icon">
//                           <FileImage size={24} />
//                         </div>

//                         <div className="selected-file-details">
//                           <strong title={file.name}>{file.name}</strong>
//                           <span>
//                             {(file.size / (1024 * 1024)).toFixed(2)} MB
//                           </span>
//                         </div>

//                         <button
//                           type="button"
//                           className="remove-file-button"
//                           onClick={clearFile}
//                           aria-label="Remove selected image"
//                         >
//                           <X size={18} />
//                         </button>
//                       </div>
//                     )}
//                   </div>

//                   <div className="upload-processing-note">
//                     <ShieldCheck size={19} />
//                     <p>
//                       <strong>Automatic image preprocessing</strong>
//                       <span>
//                         The backend verifies the image, converts it to RGB,
//                         and resizes it to fit within 1024 Ã— 1024 pixels.
//                       </span>
//                     </p>
//                   </div>

//                   <button
//                     type="submit"
//                     className="primary-button upload-submit-button"
//                     disabled={uploading || !file || !assetId}
//                   >
//                     <Upload size={17} />
//                     {uploading
//                       ? "Uploading and processing..."
//                       : "Upload Image"}
//                   </button>
//                 </form>
//               )}
//             </section>

//             <aside className="upload-side-column">
//               <section className="content-panel upload-preview-panel">
//                 <div className="upload-section-heading">
//                   <div className="upload-heading-icon">
//                     <ImageIcon size={20} />
//                   </div>

//                   <div>
//                     <h2>Image Preview</h2>
//                     <p>Check the selected image before uploading.</p>
//                   </div>
//                 </div>

//                 <div className="upload-preview-frame">
//                   {previewUrl ? (
//                     <img src={previewUrl} alt="Selected infrastructure" />
//                   ) : (
//                     <div className="upload-preview-empty">
//                       <ImageIcon size={38} />
//                       <strong>No image selected</strong>
//                       <span>Your selected image will appear here.</span>
//                     </div>
//                   )}
//                 </div>

//                 {file && (
//                   <div className="upload-preview-meta">
//                     <span className="preview-file-name" title={file.name}>
//                       {file.name}
//                     </span>
//                     <span>
//                       {(file.size / (1024 * 1024)).toFixed(2)} MB
//                     </span>
//                   </div>
//                 )}
//               </section>

//               <section className="upload-guidance-panel">
//                 <div className="upload-guidance-icon">
//                   <ShieldCheck size={21} />
//                 </div>

//                 <div>
//                   <h3>Before you upload</h3>
//                   <ul>
//                     <li>Choose the correct infrastructure asset.</li>
//                     <li>Use a clear image showing the damaged area.</li>
//                     <li>Upload JPG or PNG files up to 10 MB.</li>
//                     <li>Image preprocessing runs automatically.</li>
//                   </ul>
//                 </div>
//               </section>
//             </aside>
//           </div>
//         </div>
//       </main>
//     </div>
//   );
// }


import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AppSidebar from "../components/AppSidebar";
import { Upload, History, Image as ImageIcon, X, Activity, ArrowRight, CheckCircle2, AlertCircle, RefreshCw } from "lucide-react";
import api, { mlApi } from "../api/api";
import { hasPermission } from "../auth/permissions";

export default function ImageUpload() {
  const navigate = useNavigate();
  const canRunAnalysis = hasPermission("analysis.run");
  const [assets, setAssets] = useState([]);
  const [assignedInspections, setAssignedInspections] = useState([]);
  const [assetId, setAssetId] = useState("");
  const [inspectionId, setInspectionId] = useState("");
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [loadingAssets, setLoadingAssets] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [uploadResult, setUploadResult] = useState(null);
  const [inspecting, setInspecting] = useState(false);
  const [inspectionResult, setInspectionResult] = useState(null);
  const [referencePixels, setReferencePixels] = useState("");
  const [referenceMillimeters, setReferenceMillimeters] = useState("");
  const [gradcamImages, setGradcamImages] = useState({ original: "", heatmap: "", overlay: "" });
  const [inspectionImages, setInspectionImages] = useState({ annotated: "", mask: "" });

  function logout() {
    localStorage.removeItem("infrascan_token");
    localStorage.removeItem("infrascan_role");
    localStorage.removeItem("infrascan_permissions");
    navigate("/login", { replace: true });
  }

  useEffect(() => {
    let active = true;

    async function loadAssets() {
      try {
        const response = await api.get("/assets");
        const role = localStorage.getItem("infrascan_role") || "";
        const inspectionResponse = role.includes("inspector")
          ? await api.get("/inspections/assigned")
          : { data: [] };
        if (active) {
          setAssets(Array.isArray(response.data) ? response.data : []);
          setAssignedInspections(Array.isArray(inspectionResponse.data) ? inspectionResponse.data : []);
        }
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
            "Could not load assets. Please sign in again."
          );
        }
      } finally {
        if (active) setLoadingAssets(false);
      }
    }

    loadAssets();

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    return () => {
      if (preview) URL.revokeObjectURL(preview);
    };
  }, [preview]);

  useEffect(() => () => {
    Object.values(gradcamImages).forEach((url) => {
      if (url) URL.revokeObjectURL(url);
    });
  }, [gradcamImages]);

  useEffect(() => () => {
    Object.values(inspectionImages).forEach((url) => {
      if (url) URL.revokeObjectURL(url);
    });
  }, [inspectionImages]);

  async function loadInspectionImages(imageId, analysis) {
    const requests = [];
    if (analysis?.annotated_url) requests.push(["annotated", `/images/${imageId}/annotated`]);
    if (analysis?.segmentation?.mask_url) requests.push(["mask", `/images/${imageId}/mask`]);
    const results = await Promise.all(requests.map(async ([key, path]) => {
      try {
        const response = await api.get(path, { responseType: "blob" });
        return [key, response.data?.size ? URL.createObjectURL(response.data) : ""];
      } catch {
        return [key, ""];
      }
    }));
    setInspectionImages((previous) => {
      Object.values(previous).forEach((url) => { if (url) URL.revokeObjectURL(url); });
      return { annotated: "", mask: "", ...Object.fromEntries(results) };
    });
  }

  async function loadGradcamImages(imageId, explainability) {
    if (explainability?.status !== "available") return;
    const responses = await Promise.allSettled([
      api.get(`/images/${imageId}/original`, { responseType: "blob" }),
      api.get(`/images/${imageId}/gradcam/heatmap`, { responseType: "blob" }),
      api.get(`/images/${imageId}/gradcam/overlay`, { responseType: "blob" }),
    ]);
    setGradcamImages((previous) => {
      Object.values(previous).forEach((url) => { if (url) URL.revokeObjectURL(url); });
      return Object.fromEntries(["original", "heatmap", "overlay"].map((key, index) => [
        key,
        responses[index].status === "fulfilled" && responses[index].value.data.size > 0
          ? URL.createObjectURL(responses[index].value.data)
          : "",
      ]));
    });
  }

  function selectFile(event) {
    const selected = event.target.files?.[0];
    setError("");
    setMessage("");

    if (!selected) return;

    if (!["image/jpeg", "image/png"].includes(selected.type)) {
      setFile(null);
      setPreview("");
      setError("Only JPG and PNG images are allowed.");
      event.target.value = "";
      return;
    }

    if (selected.size > 10 * 1024 * 1024) {
      setFile(null);
      setPreview("");
      setError("The image must be 10 MB or smaller.");
      event.target.value = "";
      return;
    }

    setFile(selected);
    setUploadResult(null);
    setInspectionResult(null);
    setReferencePixels("");
    setReferenceMillimeters("");
    setPreview(URL.createObjectURL(selected));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    setUploading(true);

    try {
      const formData = new FormData();
      formData.append("asset_id", assetId);
      if (inspectionId) formData.append("inspection_id", inspectionId);
      formData.append("file", file);

      const response = await api.post("/images/upload", formData);

      setUploadResult(response.data);
      setInspectionResult(null);
      setMessage(
        `Image uploaded and preprocessed successfully. Image ID: ${response.data.image_id}`
      );
      setFile(null);
      event.target.reset();
      setAssetId("");
      setInspectionId("");
    } catch (err) {
      setError(
        err.response?.data?.detail || "Image upload failed."
      );
    } finally {
      setUploading(false);
    }
  }

  function clearFile() {
    setFile(null);
    setPreview("");
    setMessage("");
    setUploadResult(null);
    setInspectionResult(null);
  }

  async function handleRunInspection() {
    if (!uploadResult?.image_id) return;
    setInspecting(true);
    setError("");
    try {
      // Use long-timeout ML client — CPU inference can take 60–120 s
      const calibration = referencePixels || referenceMillimeters
        ? {
            method: "reference_object",
            reference_pixels: Number(referencePixels),
            reference_mm: Number(referenceMillimeters),
            pixel_space: "original_uploaded",
          }
        : null;
      const res = await mlApi.post(`/images/${uploadResult.image_id}/inspect`, calibration);
      setInspectionResult(res.data);
      await Promise.all([
        loadGradcamImages(uploadResult.image_id, res.data?.explainability),
        loadInspectionImages(uploadResult.image_id, res.data),
      ]);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "AI damage inspection failed. The ML pipeline may not be loaded on the server."
      );
    } finally {
      setInspecting(false);
    }
  }

  return (
    <div className="app-layout">
      {/* Sidebar — consistent with all other pages */}
      <AppSidebar onLogout={logout} />

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="eyebrow">IMAGE ACQUISITION</p>
            <h1>{canRunAnalysis ? "Upload &amp; Inspect" : "Upload Image"}</h1>
            <p className="muted">
              {canRunAnalysis
                ? "Upload an infrastructure image, view quality results, then run the AI inspection pipeline."
                : "Upload an infrastructure image and review its quality results. AI inspection is available to authorized inspection roles."}
            </p>
          </div>
          <Link to="/history" className="secondary-button">
            <History size={16} /> Inspection history
          </Link>
        </header>

        {/* Workflow guide banner */}
        <div className="workflow-steps">
          <span className="workflow-step done">① Upload image</span>
          <span className="workflow-arrow">→</span>
          <span className={`workflow-step ${uploadResult ? "done" : ""}`}>② Quality check</span>
          <span className="workflow-arrow">→</span>
          <span className={`workflow-step ${inspectionResult ? "done" : ""}`}>{canRunAnalysis ? "③ Run AI inspection" : "③ AI analysis by authorized role"}</span>
          <span className="workflow-arrow">→</span>
          <span className={`workflow-step ${inspectionResult ? "done" : ""}`}>④ View results</span>
        </div>

        <section className="content-panel upload-panel">

          {/* Step 1 heading */}
          <div className="step-label">
            <span className="step-number">Step 1</span>
            <strong>Select asset and upload an image</strong>
            <span className="muted small">JPG or PNG · Maximum 10 MB</span>
          </div>

          <form className="form-stack" onSubmit={handleSubmit}>
            <label htmlFor="asset-select">Infrastructure asset *</label>
            <select
              id="asset-select"
              value={assetId}
              onChange={(e) => { setAssetId(e.target.value); setInspectionId(""); }}
              required
              disabled={loadingAssets}
            >
              <option value="">
                {loadingAssets ? "Loading assets..." : "Select an asset"}
              </option>
              {assets.map((asset) => (
                <option key={asset.id} value={asset.id}>
                  {asset.name} — {asset.location} ({asset.type})
                </option>
              ))}
            </select>

            {assignedInspections.some((item) => String(item.asset_id) === String(assetId)) && <label htmlFor="inspection-context-select">Attach this upload to an assigned inspection (optional)</label>}
            {assignedInspections.some((item) => String(item.asset_id) === String(assetId)) && <select id="inspection-context-select" value={inspectionId} onChange={(event) => setInspectionId(event.target.value)}><option value="">Create a new inspection</option>{assignedInspections.filter((item) => String(item.asset_id) === String(assetId)).map((item)=><option key={item.id} value={item.id}>{item.original_filename} · {item.uploaded_at ? new Date(item.uploaded_at).toLocaleDateString("en-IN") : "Inspection " + item.id}</option>)}</select>}

            {assets.length === 0 && !loadingAssets && (
              <p className="muted small">
                No assets found.{" "}
                <Link to="/assets">Create an infrastructure asset first.</Link>
              </p>
            )}

            <label className="upload-dropzone" htmlFor="upload-file-input">
              <ImageIcon size={36} />
              <strong>Select an image to upload</strong>
              <span className="muted small">
                JPG or PNG · Maximum 10 MB · Supported formats: JPEG, PNG
              </span>
              <input
                id="upload-file-input"
                type="file"
                accept="image/jpeg,image/png"
                onChange={selectFile}
                hidden
              />
            </label>

            {preview && (file || uploadResult) && (
              <div className="image-preview">
                <img src={preview} alt="Original uploaded inspection image" />
                <div>
                  <strong>{file?.name || "Uploaded image (original)"}</strong>
                  <p className="muted small">
                    {file ? `${(file.size / (1024 * 1024)).toFixed(2)} MB` : "Use this image for reference-pixel measurements."}
                  </p>
                </div>
                <button
                  type="button"
                  className="icon-button"
                  onClick={clearFile}
                  aria-label="Remove selected image"
                >
                  <X size={18} />
                </button>
              </div>
            )}

            {error && (
              <p className="error-message" role="alert" style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                <AlertCircle size={16} style={{ flexShrink: 0 }} />
                {error}
              </p>
            )}
            {message && (
              <div className="info-message" role="status" style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                <CheckCircle2 size={16} style={{ flexShrink: 0, color: "#047857" }} />
                <span>{message}</span>
              </div>
            )}

            <button
              className="primary-button"
              disabled={!file || !assetId || uploading}
              aria-busy={uploading}
            >
              <Upload size={18} />
              {uploading ? "Uploading and preprocessing…" : "Upload image"}
            </button>
          </form>

          {/* Step 2: Quality Assessment Feedback */}
          {uploadResult?.quality_assessment && (
            <div className="upload-qa-card">
              <div className="step-label" style={{ marginBottom: "10px" }}>
                <span className="step-number">Step 2</span>
                <strong>Image quality assessment</strong>
              </div>
              <div className="qa-header">
                <div>
                  <strong>Quality Check Result</strong>
                  <p className="muted small" style={{ margin: 0 }}>
                    {uploadResult.quality_assessment.reason || "Validated format, decoding, brightness, contrast and sharpness"}
                  </p>
                </div>
                <span
                  className="badge-pill"
                  style={{
                    background: uploadResult.quality_assessment.status === "PASSED" ? "#ecfdf5" :
                                uploadResult.quality_assessment.status === "WARNING" ? "#fef3c7" : "#fee2e2",
                    color: uploadResult.quality_assessment.status === "PASSED" ? "#047857" :
                           uploadResult.quality_assessment.status === "WARNING" ? "#b45309" : "#b91c1c"
                  }}
                >
                  {uploadResult.quality_assessment.status}
                </span>
              </div>

              <div className="qa-metrics-grid">
                <div className="qa-metric">
                  <span>Sharpness Score</span>
                  <strong>{uploadResult.quality_assessment.sharpness ?? "—"}</strong>
                  <small className="metric-helper">Indicates how clear and detailed the image is. Higher values generally mean a sharper image.</small>
                </div>
                <div className="qa-metric">
                  <span>Mean Brightness</span>
                  <strong>{uploadResult.quality_assessment.brightness ?? "—"}</strong>
                  <small className="metric-helper">Shows the average brightness of the image. Helps identify images that are too dark or too bright.</small>
                </div>
                <div className="qa-metric">
                  <span>Contrast (StdDev)</span>
                  <strong>{uploadResult.quality_assessment.contrast ?? "—"}</strong>
                  <small className="metric-helper">Measures the variation between light and dark areas. Higher values indicate greater contrast.</small>
                </div>
                <div className="qa-metric">
                  <span>Processed Size</span>
                  <strong>{uploadResult.processed_width} × {uploadResult.processed_height} px</strong>
                  <small className="metric-helper">Image dimensions after resizing for model processing.</small>
                </div>
              </div>

              {/* Step 3: Run AI Inspection */}
              {!inspectionResult && canRunAnalysis && (
                <div className="inspect-action-card">
                  <div className="step-label" style={{ marginBottom: "8px" }}>
                    <span className="step-number">Step 3</span>
                    <strong>Run AI inspection pipeline</strong>
                  </div>
                  <p className="muted small" style={{ margin: "0 0 10px 0" }}>
                    Runs: MobileNetV2 crack-presence classification · YOLO11n four-class damage detection (when its selected checkpoint is installed) · U-Net crack segmentation · Geometry extraction.
                    <br />
                    <em style={{ color: "#94a3b8" }}>CPU inference can take 30–120 seconds. Please wait after clicking.</em>
                  </p>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "10px", margin: "10px 0" }}>
                    <label className="muted small">
                      Reference length on uploaded original image (pixels)
                      <input type="number" min="0.000001" step="any" value={referencePixels} onChange={(event) => setReferencePixels(event.target.value)} placeholder="Optional" style={{ display: "block", width: "100%", marginTop: "4px", padding: "8px", border: "1px solid #cbd5e1", borderRadius: "6px" }} />
                    </label>
                    <label className="muted small">
                      Actual reference length (millimetres)
                      <input type="number" min="0.000001" step="any" value={referenceMillimeters} onChange={(event) => setReferenceMillimeters(event.target.value)} placeholder="Optional" style={{ display: "block", width: "100%", marginTop: "4px", padding: "8px", border: "1px solid #cbd5e1", borderRadius: "6px" }} />
                    </label>
                  </div>
                  <small className="metric-helper">Enter a known reference measured on the same surface plane. Its pixel length is adjusted for image resizing. Without it, results remain in pixels.</small>
                  {inspecting ? (
                    <div style={{ display: "flex", alignItems: "center", gap: "10px", color: "#2458a6" }}>
                      <RefreshCw size={20} className="spin" />
                      <span>Analyzing with ML pipeline… please wait.</span>
                    </div>
                  ) : (
                    <button
                      type="button"
                      className="primary-button"
                      onClick={handleRunInspection}
                      disabled={inspecting}
                      aria-busy={inspecting}
                    >
                      <Activity size={17} />
                      Run AI Damage Inspection
                    </button>
                  )}
                </div>
              )}
              {!inspectionResult && !canRunAnalysis && (
                <div className="info-message" role="status">
                  Image uploaded successfully. AI inspection is available to authorized inspection roles.
                </div>
              )}
            </div>
          )}

          {/* Step 4: Inspection Results */}
          {inspectionResult && (
            <div className="upload-qa-card" style={{ background: "#ffffff", borderColor: "#2458a6" }}>
              <div className="step-label" style={{ marginBottom: "10px" }}>
                <span className="step-number">Step 4</span>
                <strong>AI inspection results</strong>
              </div>
              <div className="qa-header">
                <div>
                  <strong style={{ color: inspectionResult.inspection_status === "partial" ? "#b45309" : "#2458a6" }}>
                    {inspectionResult.inspection_status === "partial" ? "AI Inspection Partially Available" : "AI Damage Inspection Complete"}
                  </strong>
                  <p className="muted small" style={{ margin: 0 }}>
                    {Object.entries(inspectionResult.model_availability || {}).map(([name, state]) => `${name}: ${state}`).join(" · ") || "Inspection model results"}
                  </p>
                </div>
                <span className={`severity-chip ${inspectionResult.severity_assessment?.status === "review_required" ? "sev-review-required" : `sev-${(inspectionResult.severity_assessment?.category || "none").toLowerCase()}`}`}>
                  {inspectionResult.severity_assessment?.status === "review_required"
                    ? inspectionResult.severity_assessment.status_label
                    : inspectionResult.severity_assessment?.status === "insufficient_data"
                      ? "Severity: Insufficient data"
                      : `Severity: ${inspectionResult.severity_assessment?.category || "Unavailable"}`}
                </span>
              </div>

              <div className="qa-metrics-grid" style={{ marginTop: "12px" }}>
                <div className="qa-metric">
                  <span>{inspectionResult.classification?.task_label || "Crack presence classification"}</span>
                  <strong style={{ color: inspectionResult.classification?.status === "unavailable" ? "#b45309" : inspectionResult.classification?.class_id === 1 ? "#dc2626" : "#16a34a" }}>
                    {inspectionResult.classification?.status === "unavailable"
                      ? "Model unavailable"
                      : inspectionResult.classification?.prediction || "Unknown"}
                  </strong>
                  {inspectionResult.classification?.status === "unavailable" ? (
                    <small className="metric-helper">{inspectionResult.classification?.error || inspectionResult.classification?.reason || "The crack-presence classifier is unavailable."}</small>
                  ) : inspectionResult.classification?.prediction === "Cracked" ? (
                    <small className="metric-helper">The model identified signs of cracking in the uploaded image.</small>
                  ) : inspectionResult.classification?.prediction === "Uncracked" ? (
                    <small className="metric-helper">The model did not identify significant cracks in the uploaded image.</small>
                  ) : null}
                </div>
                {inspectionResult.classification?.status !== "unavailable" && inspectionResult.classification?.confidence != null && (
                  <div className="qa-metric">
                    <span>Confidence Score</span>
                    <strong>{(inspectionResult.classification.confidence * 100).toFixed(1)}%</strong>
                    <small className="metric-helper">Indicates how strongly the model supports its predicted class. It is not a guarantee of accuracy.</small>
                  </div>
                )}
                {inspectionResult.classification?.status === "unavailable" && (
                  <div className="qa-metric">
                    <span>Confidence Score</span>
                    <strong>—</strong>
                    <small className="metric-helper">{inspectionResult.classification?.error || inspectionResult.classification?.reason || "Classifier confidence is unavailable."}</small>
                  </div>
                )}
                <div className="qa-metric">
                  <span>YOLO Detections</span>
                  <strong>{inspectionResult.detection?.status === "unavailable"
                    ? (inspectionResult.detection?.reason?.toLowerCase().includes("pending") ? "Detection pending" : "Model unavailable")
                    : `${inspectionResult.detection?.count ?? 0} damage box(es)`}</strong>
                  {inspectionResult.detection?.status === "unavailable" && inspectionResult.detection?.reason?.toLowerCase().includes("pending") ? (
                    <small className="metric-helper">{inspectionResult.detection?.reason || "The selected four-class YOLO checkpoint is not installed in the application."}</small>
                  ) : inspectionResult.detection?.status === "unavailable" ? (
                    <small className="metric-helper">{inspectionResult.detection?.reason || "The selected four-class YOLO checkpoint is not installed in the application. This result is unavailable."}</small>
                  ) : null}
                </div>
                {inspectionResult.detection?.status === "available" && inspectionResult.detection?.detections?.length > 0 && (
                  <div className="qa-metric" style={{ gridColumn: "1 / -1" }}>
                    <span>Detected damage classes</span>
                    {inspectionResult.detection.detections.map((item, index) => (
                      <small className="metric-helper" key={`${item.class_id}-${index}`}>
                        {item.class_name} · {(item.confidence * 100).toFixed(1)}% confidence · box [{item.bbox.join(", ")}]
                      </small>
                    ))}
                  </div>
                )}
                {inspectionResult.segmentation?.status === "unavailable" ? (
                  <div className="qa-metric">
                    <span>Crack Coverage</span>
                    <strong>Model unavailable</strong>
                    <small className="metric-helper">{inspectionResult.segmentation?.reason || "The U-Net segmentation result is unavailable."}</small>
                  </div>
                ) : Number.isFinite(inspectionResult.segmentation?.crack_pixel_count) && (
                  <div className="qa-metric">
                    <span>Crack Area</span>
                    <strong>{inspectionResult.segmentation.crack_pixel_count.toLocaleString()} px</strong>
                    <small className="metric-helper">Estimated area covered by the crack in pixels.</small>
                  </div>
                )}
                {Number.isFinite(inspectionResult.segmentation?.crack_coverage_percent) && (
                  <div className="qa-metric">
                    <span>Crack Coverage</span>
                    <strong>{inspectionResult.segmentation.crack_coverage_percent}% of pixels</strong>
                  </div>
                )}
                {Number.isFinite(inspectionResult.geometry?.skeleton_length_px) && (
                  <div className="qa-metric">
                    <span>Crack Length</span>
                    <strong>{inspectionResult.geometry.skeleton_length_px} px</strong>
                    <small className="metric-helper">Estimated length of the identified crack region.</small>
                    {Number.isFinite(inspectionResult.geometry?.crack_length_mm) && <small className="metric-helper">{inspectionResult.geometry.crack_length_mm} mm (calibrated)</small>}
                  </div>
                )}
                {Number.isFinite(inspectionResult.geometry?.mean_width_px) && (
                  <div className="qa-metric">
                    <span>Mean Crack Width</span>
                    <strong>{inspectionResult.geometry.mean_width_px} px</strong>
                    <small className="metric-helper">Estimated width of the identified crack region.</small>
                    {Number.isFinite(inspectionResult.geometry?.mean_width_mm) && <small className="metric-helper">{inspectionResult.geometry.mean_width_mm} mm (calibrated)</small>}
                  </div>
                )}
                {Number.isFinite(inspectionResult.geometry?.min_width_px) && (
                  <div className="geometry-metric">
                    <span>Minimum estimated width</span>
                    <strong>{inspectionResult.geometry.min_width_px} px</strong>
                  </div>
                )}
                {Number.isFinite(inspectionResult.geometry?.max_width_px) && (
                  <div className="qa-metric">
                    <span>Max Crack Width</span>
                    <strong>{inspectionResult.geometry.max_width_px} px</strong>
                    <small className="metric-helper">Estimated width of the identified crack region.</small>
                    {Number.isFinite(inspectionResult.geometry?.max_width_mm) && <small className="metric-helper">{inspectionResult.geometry.max_width_mm} mm (calibrated)</small>}
                  </div>
                )}
              </div>

              <div style={{ marginTop: "12px", padding: "12px", border: "1px solid #e2e8f0", borderRadius: "8px" }}>
                <strong>Preliminary visual severity</strong>
                <div className="qa-metrics-grid" style={{ marginTop: "8px" }}>
                  <div className="qa-metric"><span>{inspectionResult.severity_assessment?.status === "review_required" ? "Provisional geometry score (review only)" : "Visual severity score"}</span><strong>{Number.isFinite(inspectionResult.severity_assessment?.score) ? `${inspectionResult.severity_assessment.score}/100` : "Unavailable"}</strong></div>
                  <div className="qa-metric"><span>Assessment confidence</span><strong>{inspectionResult.severity_assessment?.assessment_confidence || "Unavailable"}</strong></div>
                  <div className="qa-metric"><span>Scale calibration</span><strong>{inspectionResult.geometry?.calibration?.status === "calibrated" ? `${inspectionResult.geometry.calibration.method}: ${inspectionResult.geometry.calibration.mm_per_pixel} mm/px` : inspectionResult.geometry?.calibration?.status || "uncalibrated"}</strong></div>
                </div>
                <p className="muted small" style={{ margin: "8px 0 0" }}>{inspectionResult.severity_assessment?.explanation || "Severity could not be assessed."}</p>
                {inspectionResult.severity_assessment?.detection_context && <small className="metric-helper">YOLO context: {inspectionResult.severity_assessment.detection_context.status === "available" ? `${inspectionResult.severity_assessment.detection_context.detected_instances ?? 0} detected instances${inspectionResult.severity_assessment.detection_context.damage_categories?.length ? ` · ${inspectionResult.severity_assessment.detection_context.damage_categories.join(", ")}` : ""}` : "unavailable"}. {inspectionResult.severity_assessment.detection_context.note}</small>}
                {(inspectionResult.severity_assessment?.score_breakdown || []).map((item) => (
                  <small className="metric-helper" key={item.key}>
                    {item.name}: {item.value}{item.unit ? ` ${item.unit}` : ""} · {item.score_contribution.toFixed(1)} / {item.maximum_contribution.toFixed(0)} points
                  </small>
                ))}
                {!inspectionResult.severity_assessment?.score_breakdown?.length && (inspectionResult.severity_assessment?.contributing_factors || []).map((factor, index) => (
                  <small className="metric-helper" key={index}>{factor.name}: {factor.value}{factor.unit ? ` ${factor.unit}` : ""}{Number.isFinite(factor.maximum_contribution) && factor.maximum_contribution > 0 ? ` · ${factor.score_contribution} / ${factor.maximum_contribution} points` : Number.isFinite(factor.score_contribution) ? ` · ${factor.score_contribution} points` : ""}</small>
                ))}
                {(inspectionResult.severity_assessment?.missing_information || []).map((item, index) => <small className="metric-helper" key={index}>{item}</small>)}
                <small className="metric-helper">Classifier confidence is separate from severity confidence. This preliminary image score does not indicate structural safety or failure risk.</small>
              </div>

              {(inspectionImages.annotated || inspectionImages.mask) && (
                <div style={{ marginTop: "14px" }}>
                  <strong>Detection and segmentation outputs</strong>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "12px", marginTop: "8px" }}>
                    {inspectionImages.annotated && <div className="qa-metric"><span>Annotated inspection</span><img src={inspectionImages.annotated} alt="YOLO detections and crack geometry overlay" style={{ width: "100%", height: "auto", borderRadius: "6px", marginTop: "6px" }} /></div>}
                    {inspectionImages.mask && <div className="qa-metric"><span>Generated crack mask</span><img src={inspectionImages.mask} alt="Binary U-Net crack segmentation mask" style={{ width: "100%", height: "auto", borderRadius: "6px", marginTop: "6px" }} /></div>}
                  </div>
                </div>
              )}

              <div style={{ marginTop: "14px" }}>
                <strong>Explainable AI</strong>
                <p className="muted small">{inspectionResult.explainability?.explanation}</p>
                {inspectionResult.explainability?.status === "available" ? (
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "12px" }}>
                    {[["Original image", gradcamImages.original], ["Grad-CAM heatmap", gradcamImages.heatmap], ["Grad-CAM overlay", gradcamImages.overlay]].map(([label, src]) => (
                      <div key={label} className="qa-metric"><span>{label}</span>{src ? <img src={src} alt={label} style={{ width: "100%", height: "auto", borderRadius: "6px", marginTop: "6px" }} /> : <small className="metric-helper">Image unavailable.</small>}</div>
                    ))}
                  </div>
                ) : <small className="metric-helper">Grad-CAM is unavailable for this result.</small>}
              </div>

              <div style={{ marginTop: "14px", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px" }}>
                <span className="muted small">* Scale status: {inspectionResult.geometry?.calibration?.status || "uncalibrated"}. Measurements in millimetres are shown only when a valid scale was supplied.</span>
                <Link to="/history" className="secondary-button">
                  View in Inspection History <ArrowRight size={15} />
                </Link>
              </div>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
