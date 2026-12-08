// // {showForm && (
// //   <section className="content-panel asset-form-panel">
// //     <div className="asset-form-header">
// //       <div>
// //         <p className="page-eyebrow">
// //           INFRASTRUCTURE MANAGEMENT
// //         </p>
// //         <h2>{editingId ? "Edit Asset" : "Add New Asset"}</h2>
// //         <p className="page-description">
// //           Enter the details of the infrastructure asset below.
// //         </p>
// //       </div>

// //       <button
// //         type="button"
// //         className="asset-close-button"
// //         onClick={() => setShowForm(false)}
// //         aria-label="Close form"
// //       >
// //         <X size={20} />
// //       </button>
// //     </div>

// //     <form onSubmit={handleSubmit} className="asset-form">
// //       <div className="asset-form-grid">
// //         <label className="asset-field">
// //           <span>Asset name <span className="required-star">*</span></span>
// //           <input
// //             required
// //             maxLength={100}
// //             value={form.name}
// //             onChange={(event) =>
// //               setForm({ ...form, name: event.target.value })
// //             }
// //             placeholder="e.g. Main Road Bridge"
// //           />
// //         </label>

// //         <label className="asset-field">
// //           <span>Asset type <span className="required-star">*</span></span>
// //           <select
// //             required
// //             value={form.type}
// //             onChange={(event) =>
// //               setForm({ ...form, type: event.target.value })
// //             }
// //           >
// //             <option value="">Select asset type</option>
// //             <option value="Bridge">Bridge</option>
// //             <option value="Road">Road</option>
// //             <option value="Building">Building</option>
// //             <option value="Pavement">Pavement</option>
// //             <option value="Flyover">Flyover</option>
// //             <option value="Other">Other</option>
// //           </select>
// //         </label>

// //         <label className="asset-field asset-field-full">
// //           <span>Location <span className="required-star">*</span></span>
// //           <div className="asset-location-input">
// //             <MapPin size={18} />
// //             <input
// //               required
// //               maxLength={200}
// //               value={form.location}
// //               onChange={(event) =>
// //                 setForm({ ...form, location: event.target.value })
// //               }
// //               placeholder="Enter city, area, or exact location"
// //             />
// //           </div>
// //         </label>
// //       </div>

// //       {error && (
// //         <div className="asset-form-error" role="alert">
// //           {error}
// //         </div>
// //       )}

// //       <div className="asset-form-footer">
// //         <button
// //           type="button"
// //           className="secondary-button"
// //           onClick={() => {
// //             setShowForm(false);
// //             setError("");
// //           }}
// //         >
// //           Cancel
// //         </button>

// //         <button type="submit" className="primary-button">
// //           <Plus size={17} />
// //           {editingId ? "Save Changes" : "Create Asset"}
// //         </button>
// //       </div>
// //     </form>
// //   </section>
// // )}

// import { useState } from "react";
// import { Plus, X, MapPin } from "lucide-react";
// import "../index.css";

// export default function Assets() {
//   const [showForm, setShowForm] = useState(false);
//   const [assets, setAssets] = useState([]);
//   const [error, setError] = useState("");
//   const [form, setForm] = useState({
//     name: "",
//     type: "",
//     location: "",
//   });

//   function handleSubmit(event) {
//     event.preventDefault();
//     setError("");

//     setAssets((previous) => [
//       ...previous,
//       { ...form, id: Date.now() },
//     ]);

//     setForm({ name: "", type: "", location: "" });
//     setShowForm(false);
//   }

//   return (
//     <main className="dashboard-main">
//       <div className="page-container">
//         <div className="heading-row">
//           <div>
//             <p className="page-eyebrow">INFRASTRUCTURE MANAGEMENT</p>
//             <h1 className="page-heading">Infrastructure Assets</h1>
//             <p className="page-description">
//               Manage and view your infrastructure assets.
//             </p>
//           </div>

//           <button
//             className="btn btn-primary"
//             onClick={() => {
//               setError("");
//               setShowForm(true);
//             }}
//           >
//             <Plus size={17} /> Add Asset
//           </button>
//         </div>

//         {showForm && (
//           <section className="panel asset-form-panel">
//             <div className="asset-form-header">
//               <div>
//                 <h2>Add New Asset</h2>
//                 <p className="page-description">
//                   Enter the infrastructure asset details.
//                 </p>
//               </div>

//               <button
//                 type="button"
//                 className="asset-close-button"
//                 onClick={() => setShowForm(false)}
//                 aria-label="Close form"
//               >
//                 <X size={20} />
//               </button>
//             </div>

//             <form onSubmit={handleSubmit} className="asset-form">
//               <div className="form-grid">
//                 <div className="form-group">
//                   <label htmlFor="asset-name">Asset name *</label>
//                   <input
//                     id="asset-name"
//                     className="form-control"
//                     required
//                     maxLength={100}
//                     value={form.name}
//                     onChange={(event) =>
//                       setForm({ ...form, name: event.target.value })
//                     }
//                     placeholder="e.g. Main Road Bridge"
//                   />
//                 </div>

//                 <div className="form-group">
//                   <label htmlFor="asset-type">Asset type *</label>
//                   <select
//                     id="asset-type"
//                     className="form-control"
//                     required
//                     value={form.type}
//                     onChange={(event) =>
//                       setForm({ ...form, type: event.target.value })
//                     }
//                   >
//                     <option value="">Select asset type</option>
//                     <option value="Bridge">Bridge</option>
//                     <option value="Road">Road</option>
//                     <option value="Building">Building</option>
//                     <option value="Pavement">Pavement</option>
//                     <option value="Flyover">Flyover</option>
//                     <option value="Other">Other</option>
//                   </select>
//                 </div>

//                 <div className="form-group">
//                   <label htmlFor="asset-location">Location *</label>
//                   <div className="asset-location-input">
//                     <MapPin size={18} />
//                     <input
//                       id="asset-location"
//                       className="form-control"
//                       required
//                       maxLength={200}
//                       value={form.location}
//                       onChange={(event) =>
//                         setForm({ ...form, location: event.target.value })
//                       }
//                       placeholder="Enter asset location"
//                     />
//                   </div>
//                 </div>
//               </div>

//               {error && (
//                 <div className="alert alert-error" role="alert">
//                   {error}
//                 </div>
//               )}

//               <div className="form-actions">
//                 <button
//                   type="button"
//                   className="btn btn-secondary"
//                   onClick={() => setShowForm(false)}
//                 >
//                   Cancel
//                 </button>

//                 <button type="submit" className="btn btn-primary">
//                   <Plus size={17} /> Create Asset
//                 </button>
//               </div>
//             </form>
//           </section>
//         )}

//         <section className="panel">
//           <div className="panel-header">
//             <h2 className="panel-title">Asset List</h2>
//             <span className="badge badge-info">
//               {assets.length} assets
//             </span>
//           </div>

//           {assets.length === 0 ? (
//             <div className="empty-state">
//               <h3>No assets added yet</h3>
//               <p>Select “Add Asset” to create your first asset.</p>
//             </div>
//           ) : (
//             <div className="table-container">
//               <table className="data-table">
//                 <thead>
//                   <tr>
//                     <th>Asset Name</th>
//                     <th>Type</th>
//                     <th>Location</th>
//                   </tr>
//                 </thead>
//                 <tbody>
//                   {assets.map((asset) => (
//                     <tr key={asset.id}>
//                       <td>{asset.name}</td>
//                       <td>{asset.type}</td>
//                       <td>{asset.location}</td>
//                     </tr>
//                   ))}
//                 </tbody>
//               </table>
//             </div>
//           )}
//         </section>
//       </div>
//     </main>
//   );
// }

import { useCallback, useEffect, useState } from "react";

import AppSidebar from "../components/AppSidebar";
import { Building2, Plus, MapPin, Trash2, RefreshCw } from "lucide-react";
import api from "../api/api";
import { hasPermission } from "../auth/permissions";

export default function Assets() {
  const [assets, setAssets] = useState([]);
  const [search, setSearch] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [coordinateAssetId, setCoordinateAssetId] = useState(null);
  const [coordinateForm, setCoordinateForm] = useState({ latitude: "", longitude: "" });

  const [form, setForm] = useState({
    name: "",
    type: "",
    location: "",
    latitude: "",
    longitude: "",
  });

  const canRegisterAssets = hasPermission("assets.create");

  const loadAssets = useCallback(async (signal) => {
    try {
      const response = await api.get("/assets", { signal });
      if (!signal?.aborted) setAssets(Array.isArray(response.data) ? response.data : []);
    } catch (err) {
      if (!signal?.aborted) setError(err.response?.data?.detail || "Could not load assets. Check your login and backend.");
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => loadAssets(controller.signal), 0);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [loadAssets]);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    setSaving(true);

    try {
      const response = await api.post("/assets", {
        name: form.name.trim(),
        type: form.type,
        location: form.location.trim(),
        latitude: form.latitude === "" ? null : Number(form.latitude),
        longitude: form.longitude === "" ? null : Number(form.longitude),
      });

      setAssets((previous) => [...previous, response.data]);
      setForm({ name: "", type: "", location: "", latitude: "", longitude: "" });
      setShowForm(false);
      setMessage("Asset saved successfully.");
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to save this asset."
      );
    } finally {
      setSaving(false);
    }
  }

  function editCoordinates(asset) {
    setCoordinateAssetId(asset.id);
    setCoordinateForm({
      latitude: asset.latitude ?? "",
      longitude: asset.longitude ?? "",
    });
    setError("");
    setMessage("");
  }

  async function saveCoordinates(asset) {
    setError("");
    setMessage("");
    if (coordinateForm.latitude === "" || coordinateForm.longitude === "") {
      setError("Enter both latitude and longitude, or leave the asset unmapped.");
      return;
    }
    const latitude = Number(coordinateForm.latitude);
    const longitude = Number(coordinateForm.longitude);
    if (!Number.isFinite(latitude) || latitude < -90 || latitude > 90 || !Number.isFinite(longitude) || longitude < -180 || longitude > 180) {
      setError("Latitude must be -90 to 90 and longitude must be -180 to 180.");
      return;
    }
    try {
      const response = await api.put(`/assets/${asset.id}`, {
        name: asset.name,
        type: asset.type,
        location: asset.location,
        latitude,
        longitude,
      });
      setAssets((previous) => previous.map((item) => item.id === asset.id ? response.data : item));
      setCoordinateAssetId(null);
      setMessage(`GPS coordinates saved for ${asset.name}.`);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to save asset coordinates.");
    }
  }

  async function deleteAsset(asset) {
    if (
      !window.confirm(`Delete "${asset.name}"? This cannot be undone.`)
    ) {
      return;
    }

    setError("");
    setMessage("");

    try {
      await api.delete(`/assets/${asset.id}`);
      setAssets((previous) =>
        previous.filter((item) => item.id !== asset.id)
      );
      setMessage("Asset deleted successfully.");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to delete the asset. Admin access may be required."
      );
    }
  }

  const filteredAssets = assets.filter((asset) =>
    `${asset.name} ${asset.type} ${asset.location}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  return (
    <div className="app-layout">
      <AppSidebar />

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="eyebrow">INFRASTRUCTURE MANAGEMENT</p>
            <h1>Infrastructure assets</h1>
            <p className="muted">
              Manage your registered infrastructure.
            </p>
          </div>
          {canRegisterAssets && <button
            className="primary-button compact"
            onClick={() => {
              setShowForm((value) => !value);
              setError("");
            }}
          >
            <Plus size={18} /> Add asset
          </button>}
        </header>

        {error && <p className="error-message" role="alert">{error}</p>}
        {message && <p className="info-message">{message}</p>}

        {showForm && canRegisterAssets && (
          <section className="content-panel">
            <h2>Add new asset</h2>
            <form className="form-stack" onSubmit={handleSubmit}>
              <label htmlFor="asset-name">Asset name *</label>
              <input
                id="asset-name"
                value={form.name}
                maxLength={100}
                onChange={(e) =>
                  setForm({ ...form, name: e.target.value })
                }
                placeholder="e.g. Main Road Bridge"
                required
              />

              <label htmlFor="asset-type">Asset type *</label>
              <select
                id="asset-type"
                value={form.type}
                onChange={(e) =>
                  setForm({ ...form, type: e.target.value })
                }
                required
              >
                <option value="">Select asset type</option>
                <option value="Bridge">Bridge</option>
                <option value="Road">Road</option>
                <option value="Building">Building</option>
                <option value="Pavement">Pavement</option>
                <option value="Flyover">Flyover</option>
                <option value="Other">Other</option>
              </select>

              <label htmlFor="asset-location">Location *</label>
              <input
                id="asset-location"
                value={form.location}
                maxLength={200}
                onChange={(e) =>
                  setForm({ ...form, location: e.target.value })
                }
                placeholder="City, area, or address"
                required
              />

              <div className="coordinate-entry">
                <p className="muted small">GPS coordinates are optional. Enter real coordinates only; no location is inferred from the address.</p>
                <div className="form-grid">
                  <div className="form-group">
                    <label htmlFor="asset-latitude">Latitude</label>
                    <input id="asset-latitude" type="number" min="-90" max="90" step="any" value={form.latitude} onChange={(e) => setForm({ ...form, latitude: e.target.value })} placeholder="e.g. 12.9716" />
                  </div>
                  <div className="form-group">
                    <label htmlFor="asset-longitude">Longitude</label>
                    <input id="asset-longitude" type="number" min="-180" max="180" step="any" value={form.longitude} onChange={(e) => setForm({ ...form, longitude: e.target.value })} placeholder="e.g. 77.5946" />
                  </div>
                </div>
              </div>

              <div className="button-row">
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => setShowForm(false)}
                >
                  Cancel
                </button>
                <button className="primary-button" disabled={saving}>
                  <Plus size={17} />
                  {saving ? "Saving..." : "Save asset"}
                </button>
              </div>
            </form>
          </section>
        )}

        <section className="content-panel">
          <div className="section-heading">
            <div>
              <h2>Asset directory</h2>
              <p className="muted">
                {assets.length} assets loaded from the database
              </p>
            </div>

            <input
              className="search-input"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search assets..."
            />

            <button
              className="secondary-button"
              onClick={() => { setLoading(true); setError(""); loadAssets(); }}
              disabled={loading}
            >
              <RefreshCw size={16} /> Refresh
            </button>
          </div>

          {loading ? (
            <p className="muted">Loading assets...</p>
          ) : filteredAssets.length === 0 ? (
            <div className="empty-state">
              <Building2 size={35} />
              <h3>No assets found</h3>
              <p>Add an asset or change your search.</p>
            </div>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Type</th>
                    <th>Location</th>
                    <th>GPS coordinates</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredAssets.map((asset) => (
                    <tr key={asset.id}>
                      <td>{asset.name}</td>
                      <td>
                        <span className="status-chip">{asset.type}</span>
                      </td>
                      <td><MapPin size={15} /> {asset.location}</td>
                      <td>
                        {coordinateAssetId === asset.id ? (
                          <div className="coordinate-inline-editor">
                            <input aria-label={`Latitude for ${asset.name}`} type="number" min="-90" max="90" step="any" value={coordinateForm.latitude} onChange={(e) => setCoordinateForm({ ...coordinateForm, latitude: e.target.value })} placeholder="Latitude" />
                            <input aria-label={`Longitude for ${asset.name}`} type="number" min="-180" max="180" step="any" value={coordinateForm.longitude} onChange={(e) => setCoordinateForm({ ...coordinateForm, longitude: e.target.value })} placeholder="Longitude" />
                            <button className="secondary-button" onClick={() => saveCoordinates(asset)}>Save GPS</button>
                            <button className="secondary-button" onClick={() => setCoordinateAssetId(null)}>Cancel</button>
                          </div>
                        ) : asset.latitude != null && asset.longitude != null ? (
                          <span>{asset.latitude}, {asset.longitude}</span>
                        ) : (
                          <span className="muted small">Not provided</span>
                        )}
                      </td>
                      <td>
                        <div className="asset-actions">
                          {hasPermission("assets.update") && <button className="secondary-button" onClick={() => editCoordinates(asset)}>{asset.latitude != null && asset.longitude != null ? "Edit GPS" : "Add GPS"}</button>}
                          {hasPermission("assets.delete") && <button className="icon-button danger" onClick={() => deleteAsset(asset)} aria-label={`Delete ${asset.name}`}><Trash2 size={17} /></button>}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
