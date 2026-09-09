const express = require("express");
const cors = require("cors");
require("dotenv").config();

const app = express();

const PORT = process.env.PORT || 5000;

app.use(cors());
app.use(express.json());

app.get("/api/health", (req, res) => {
  res.json({
    success: true,
    message: "HemoGo backend is running",
    service: "HemoGo API",
  });
});

app.listen(PORT, () => {
  console.log(`HemoGo API running on http://localhost:${PORT}`);
});