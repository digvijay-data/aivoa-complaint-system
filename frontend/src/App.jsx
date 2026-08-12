import { useState } from "react";
import "./App.css";

function App() {
  const [complaintText, setComplaintText] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [formData, setFormData] = useState({
    customer_name: "",
    product_name: "",
    product_strength: "",
    batch_number: "",
    manufacturing_date: "",
    expiry_date: "",
    quantity_affected: "",
    complaint_date: "",
    complaint_description: "",
    category: "",
    severity: "",
    priority: "",
  });

  const updateField = (field, value) => {
    setFormData({
      ...formData,
      [field]: value,
    });
  };
  
  const analyzePDF = async () => {
  if (!selectedFile) {
    setError("Please select a PDF first.");
    return;
  }

  setLoading(true);
  setError("");
  setResult(null);

  try {
    const formData = new FormData();

    formData.append("file", selectedFile);

    const response = await fetch(
      "http://127.0.0.1:8000/analyze-pdf",
      {
        method: "POST",
        body: formData,
      }
    );

    if (!response.ok) {
      throw new Error("Failed to analyze PDF.");
    }

    const data = await response.json();

    setResult(data);

    setFormData({
      customer_name: data.customer_name || "",
      product_name: data.product_name || "",
      product_strength: data.product_strength || "",
      batch_number: data.batch_number || "",
      manufacturing_date: data.manufacturing_date || "",
      expiry_date: data.expiry_date || "",
      quantity_affected: data.quantity_affected || "",
      complaint_date: data.complaint_date || "",
      complaint_description: data.complaint_description || "",
      category: data.category || "",
      severity: data.severity || "",
      priority: data.priority || "",
    });

  } catch (err) {
    setError(err.message);
  } finally {
    setLoading(false);
  }
}; 

  const analyzeComplaint = async () => {
    if (!complaintText.trim()) {
      setError("Please enter a customer complaint first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/analyze-complaint",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            complaint_text: complaintText,
          }),
        }
      );

      if (!response.ok) {
        throw new Error("Failed to analyze complaint.");
      }

      const data = await response.json();

      setResult(data);

      setFormData({
        customer_name: data.customer_name || "",
        product_name: data.product_name || "",
        product_strength: data.product_strength || "",
        batch_number: data.batch_number || "",
        manufacturing_date: data.manufacturing_date || "",
        expiry_date: data.expiry_date || "",
        quantity_affected: data.quantity_affected || "",
        complaint_date: data.complaint_date || "",
        complaint_description: data.complaint_description || "",
        category: data.category || "",
        severity: data.severity || "",
        priority: data.priority || "",
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const saveComplaint = async () => {
    if (!formData.customer_name || !formData.product_name) {
    alert("Please analyze a complaint before saving.");
    return;
    }
    try {
      const response = await fetch(
        "http://127.0.0.1:8000/complaints",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(formData),
        }
      );

      if (!response.ok) {
        throw new Error("Failed to save complaint.");
      }

      const data = await response.json();

      alert(
        `Complaint saved successfully! ID: ${data.complaint_id}`
      );
    } catch (err) {
      alert(err.message);
    }
  };

  return (
    <div className="container">

      <h1 className="title">
        AIVOA Complaint Management System
      </h1>

      <div className="workspace">

        {/* LEFT SIDE */}
        <div className="card">

          <h2>Log Customer Complaint</h2>

          <div className="form-grid">

            <input
              value={formData.customer_name}
              onChange={(e) =>
                updateField("customer_name", e.target.value)
              }
              placeholder="Customer Name"
            />

            <input
              value={formData.product_name}
              onChange={(e) =>
                updateField("product_name", e.target.value)
              }
              placeholder="Product Name"
            />

            <input
              value={formData.product_strength}
              onChange={(e) =>
                updateField("product_strength", e.target.value)
              }
              placeholder="Product Strength"
            />

            <input
              value={formData.batch_number}
              onChange={(e) =>
                updateField("batch_number", e.target.value)
              }
              placeholder="Batch Number"
            />

            <input
              value={formData.manufacturing_date}
              onChange={(e) =>
                updateField(
                  "manufacturing_date",
                  e.target.value
                )
              }
              placeholder="Manufacturing Date"
            />

            <input
              value={formData.expiry_date}
              onChange={(e) =>
                updateField("expiry_date", e.target.value)
              }
              placeholder="Expiry Date"
            />

            <input
              value={formData.quantity_affected}
              onChange={(e) =>
                updateField(
                  "quantity_affected",
                  e.target.value
                )
              }
              placeholder="Quantity Affected"
            />

            <input
              value={formData.complaint_date}
              onChange={(e) =>
                updateField("complaint_date", e.target.value)
              }
              placeholder="Complaint Date"
            />

            <textarea
              className="full"
              value={formData.complaint_description}
              onChange={(e) =>
                updateField(
                  "complaint_description",
                  e.target.value
                )
              }
              placeholder="Complaint Description"
              rows="4"
            />

            <select
              value={formData.category}
              onChange={(e) =>
                updateField("category", e.target.value)
              }
            >
              <option value="">Category</option>
              <option value="Packaging">Packaging</option>
              <option value="Product Quality">
                Product Quality
              </option>
              <option value="Delivery">Delivery</option>
              <option value="Other">Other</option>
            </select>

            <select
              value={formData.severity}
              onChange={(e) =>
                updateField("severity", e.target.value)
              }
            >
              <option value="">Severity</option>
              <option value="Low">Low</option>
              <option value="Medium">Medium</option>
              <option value="High">High</option>
            </select>

            <select
              value={formData.priority}
              onChange={(e) =>
                updateField("priority", e.target.value)
              }
            >
              <option value="">Priority</option>
              <option value="Low">Low</option>
              <option value="Medium">Medium</option>
              <option value="High">High</option>
            </select>

          </div>

          <button
            className="save"
            onClick={saveComplaint}
            disabled={!result}
          >
            Save Complaint
          </button>

        </div>


        {/* RIGHT SIDE */}
        <div className="card">
          <input
           type="file"
             accept=".pdf"
             onChange={(e) => {
             setSelectedFile(e.target.files[0]);
          }}
          />
          <button
           className="analyze"
           onClick={analyzePDF}
           disabled={loading || !selectedFile}
          >
           {loading ? "Analyzing PDF..." : "Analyze PDF"}
          </button>
          <h2>AI Complaint Intake Assistant</h2>

          <p>
            Paste the customer complaint below and let AI
            extract the complaint information automatically.
          </p>

          <textarea
            value={complaintText}
            onChange={(e) =>
              setComplaintText(e.target.value)
            }
            placeholder="Paste customer complaint here..."
            rows="12"
          />

          <button
            className="analyze"
            onClick={analyzeComplaint}
            disabled={loading}
          >
            {loading
              ? "Analyzing Complaint..."
              : "Analyze Complaint"}
          </button>

          {error && (
            <div className="result">
              <strong>Error:</strong>
              <p>{error}</p>
            </div>
          )}

          {result && !error && (
          <div className="result">
           <h3>AI Analysis Completed</h3>

          <p>
          The complaint was analyzed successfully and
           the information was extracted automatically.
           </p>

         <hr />

         <p>
        <strong>Complaint Category:</strong>{" "}
        {result.category}
       </p>

      <p>
      <strong>Severity:</strong>{" "}
      {result.severity}
      </p>

    <p>
      <strong>Priority:</strong>{" "}
      {result.priority}
    </p>

    <hr />

        <p>
        <strong>AI Risk Assessment:</strong>
       </p>

        <p>
         The AI system assessed the complaint based on
         the reported product issue and assigned the
         category, severity, and priority shown above.
          </p>
         </div>
         )}
        </div>

      </div>

    </div>
  );
}

export default App;