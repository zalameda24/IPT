// Auto-hide alerts after 5 seconds
document.addEventListener("DOMContentLoaded", () => {
  const alerts = document.querySelectorAll(".alert")
  const bootstrap = window.bootstrap // Declare the bootstrap variable
  alerts.forEach((alert) => {
    setTimeout(() => {
      const bsAlert = new bootstrap.Alert(alert)
      bsAlert.close()
    }, 5000)
  })
})

// Format date inputs
function formatDate(dateString) {
  if (!dateString) return ""
  const date = new Date(dateString)
  return date.toISOString().split("T")[0]
}

// Calculate age from birthday
function calculateAge(birthDate) {
  const today = new Date()
  let age = today.getFullYear() - new Date(birthDate).getFullYear()
  const monthDiff = today.getMonth() - new Date(birthDate).getMonth()
  if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < new Date(birthDate).getDate())) {
    age--
  }
  return age
}

// Birthday input listener to calculate age
const birthdayInput = document.getElementById("birthday")
if (birthdayInput) {
  birthdayInput.addEventListener("change", function () {
    const ageInput = document.getElementById("age")
    if (ageInput && this.value) {
      ageInput.value = calculateAge(this.value)
    }
  })
}
