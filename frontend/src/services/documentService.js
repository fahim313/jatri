import api from "./api";

export const getDocuments = async () => {
  const response = await api.get("/documents/");
  return response.data;
};

export const getDocument = async (documentId) => {
  const response = await api.get(`/documents/${documentId}`);
  return response.data;
};

export const uploadDocument = async (
  { file, title, sourceType, sourceUrl, description },
  onProgress
) => {
  const formData = new FormData();

  formData.append("file", file);
  formData.append("title", title);
  formData.append("source_type", sourceType);

  if (sourceUrl) {
    formData.append("source_url", sourceUrl);
  }

  if (description) {
    formData.append("description", description);
  }

  const response = await api.post("/documents/", formData, {
    onUploadProgress: (event) => {
      if (onProgress && event.total) {
        onProgress(Math.round((event.loaded * 100) / event.total));
      }
    },
  });

  return response.data;
};

export const reviewDocument = async (
  documentId,
  decision,
  rejectionReason = null
) => {
  const normalizedDecision =
    decision?.toLowerCase() === "approved"
      ? "Approved"
      : decision?.toLowerCase() === "rejected"
        ? "Rejected"
        : null;

  if (!normalizedDecision) {
    throw new Error("Invalid document review decision.");
  }

  if (normalizedDecision === "Rejected" && !rejectionReason?.trim()) {
    throw new Error("A rejection reason is required.");
  }

  const payload = {
    status: normalizedDecision,
  };

  if (normalizedDecision === "Rejected") {
    payload.rejection_reason = rejectionReason.trim();
  }

  const response = await api.patch(
    `/documents/${documentId}/review`,
    payload
  );

  return response.data;
};

export const deleteDocument = async (documentId) => {
  const response = await api.delete(`/documents/${documentId}`);
  return response.data;
};