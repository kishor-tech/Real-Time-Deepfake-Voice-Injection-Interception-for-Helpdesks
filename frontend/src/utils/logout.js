
export const logoutUser = (navigate) => {
  // Clear authentication data
  localStorage.removeItem("voiceguard_access_token");
  localStorage.removeItem("voiceguard_user");

  sessionStorage.removeItem("voiceguard_access_token");
  sessionStorage.removeItem("voiceguard_user");

  // Redirect to login
  navigate("/login", { replace: true });
};
