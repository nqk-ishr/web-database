import ReactDOM from "react-dom/client";
import Providers from "../../providers";
import OwnerRoutes from "./routes";
import "../../styles/index.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <Providers portal="owner"><OwnerRoutes /></Providers>
);
