/* ==========================================================================
   LifeLine – Community Blood Donor & Acceptor Finder
   Frontend Interactivity, Validation, Safe Contact Modal & Dynamic Districts
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
    initMobileNavbar();
    initDistrictSuggestions();
    initCompatibilityChart();
    initSafeConnectionModal();
    initCopyButtons();
    initDirectChatRoom();
    initDonorRegistrationValidation();
    initBloodRequestValidation();
    initContactFormValidation();
    initAdminTableSearch();
});

/* --------------------------------------------------------------------------
   1. Responsive Mobile Navigation Toggle
   -------------------------------------------------------------------------- */
function initMobileNavbar() {
    const toggleBtn = document.getElementById("navToggle");
    const navMenu = document.getElementById("navMenu");
    if (!toggleBtn || !navMenu) return;

    toggleBtn.addEventListener("click", () => {
        const isOpen = navMenu.classList.toggle("open");
        toggleBtn.setAttribute("aria-expanded", String(isOpen));
    });

    navMenu.querySelectorAll("a").forEach((link) => {
        link.addEventListener("click", () => {
            navMenu.classList.remove("open");
            toggleBtn.setAttribute("aria-expanded", "false");
        });
    });
}

/* --------------------------------------------------------------------------
   2. State -> District Suggestions (Datalist for Flexible Urban & Rural Entry)
   -------------------------------------------------------------------------- */
const STATE_DISTRICTS = {
    "Andhra Pradesh": ["Visakhapatnam", "Vijayawada", "Guntur", "Tirupati", "Kurnool", "Nellore"],
    "Assam": ["Kamrup Metropolitan", "Dibrugarh", "Jorhat", "Silchar", "Nagaon"],
    "Bihar": ["Patna", "Gaya", "Muzaffarpur", "Bhagalpur", "Darbhanga"],
    "Chhattisgarh": ["Raipur", "Bilaspur", "Durg", "Korba", "Jagdalpur"],
    "Delhi": ["New Delhi", "Central Delhi", "South Delhi", "North Delhi", "West Delhi", "East Delhi"],
    "Goa": ["North Goa", "South Goa"],
    "Gujarat": ["Ahmedabad", "Surat", "Vadodara", "Rajkot", "Bhavnagar", "Gandhinagar"],
    "Haryana": ["Gurugram", "Faridabad", "Panipat", "Ambala", "Karnal", "Hisar"],
    "Karnataka": ["Bengaluru Urban", "Mysuru", "Mangaluru", "Hubballi-Dharwad", "Belagavi", "Kalaburagi"],
    "Kerala": ["Ernakulam", "Thiruvananthapuram", "Kozhikode", "Thrissur", "Kottayam", "Kannur"],
    "Madhya Pradesh": ["Bhopal", "Indore", "Jabalpur", "Gwalior", "Ujjain"],
    "Maharashtra": ["Pune", "Mumbai", "Nagpur", "Nashik", "Thane", "Chhatrapati Sambhajinagar", "Kolhapur", "Solapur"],
    "Odisha": ["Khordha", "Cuttack", "Sundargarh", "Ganjam", "Sambalpur"],
    "Punjab": ["Ludhiana", "Amritsar", "Jalandhar", "Patiala", "Mohali"],
    "Rajasthan": ["Jaipur", "Jodhpur", "Udaipur", "Kota", "Ajmer", "Bikaner"],
    "Tamil Nadu": ["Chennai", "Coimbatore", "Madurai", "Tiruchirappalli", "Salem", "Vellore"],
    "Telangana": ["Hyderabad", "Warangal", "Nizamabad", "Karimnagar", "Khammam", "Rangareddy"],
    "Uttar Pradesh": ["Lucknow", "Kanpur Nagar", "Varanasi", "Prayagraj", "Agra", "Noida", "Ghaziabad"],
    "Uttarakhand": ["Dehradun", "Haridwar", "Nainital", "Udham Singh Nagar"],
    "West Bengal": ["Kolkata", "Howrah", "Darjeeling", "Siliguri", "North 24 Parganas", "Paschim Bardhaman"]
};

function initDistrictSuggestions() {
    const stateSelects = document.querySelectorAll("select[data-district-target]");
    stateSelects.forEach((selectEl) => {
        const targetId = selectEl.getAttribute("data-district-target");
        const datalist = document.getElementById(targetId);
        if (!datalist) return;

        const populate = () => {
            const state = selectEl.value;
            const districts = STATE_DISTRICTS[state] || [];
            datalist.innerHTML = "";
            districts.forEach((d) => {
                const option = document.createElement("option");
                option.value = d;
                datalist.appendChild(option);
            });
        };

        populate();
        selectEl.addEventListener("change", populate);
    });
}

/* --------------------------------------------------------------------------
   3. Interactive Blood Group Compatibility Chart
   -------------------------------------------------------------------------- */
function initCompatibilityChart() {
    const selector = document.getElementById("compatSelector");
    const chartData = window.LIFELINE_COMPATIBILITY;
    if (!selector || !chartData) return;

    const selectedGroupLabel = document.getElementById("selectedGroupLabel");
    const canReceiveLabel = document.getElementById("canReceiveLabel");
    const canDonateLabel = document.getElementById("canDonateLabel");
    const buttons = selector.querySelectorAll(".compat-btn");
    const rows = document.querySelectorAll("tr[data-row-blood]");

    buttons.forEach((btn) => {
        btn.addEventListener("click", () => {
            const bg = btn.getAttribute("data-blood");
            const entry = chartData[bg];
            if (!entry) return;

            buttons.forEach((b) => b.classList.remove("active"));
            btn.classList.add("active");

            if (selectedGroupLabel) selectedGroupLabel.textContent = bg;
            if (canReceiveLabel) canReceiveLabel.textContent = entry.receive_from.join(", ");
            if (canDonateLabel) canDonateLabel.textContent = entry.donate_to.join(", ");

            rows.forEach((row) => {
                if (row.getAttribute("data-row-blood") === bg) {
                    row.classList.add("compat-row-active");
                } else {
                    row.classList.remove("compat-row-active");
                }
            });
        });
    });
}

/* --------------------------------------------------------------------------
   4. Direct Donor-Patient Connection Modal (AJAX + Immediate Contact Reveal)
   -------------------------------------------------------------------------- */
function initSafeConnectionModal() {
    const modal = document.getElementById("connectionModal");
    const form = document.getElementById("connectionForm");
    if (!modal || !form) return;

    const closeBtn = document.getElementById("closeModalBtn");
    const cancelBtn = document.getElementById("cancelModalBtn");
    const modalTitle = document.getElementById("modalTitle");
    const modalSubtitle = document.getElementById("modalSubtitle");
    const modalFeedback = document.getElementById("modalFeedback");
    const modalDirectReveal = document.getElementById("modalDirectReveal");
    const targetTypeInput = document.getElementById("connTargetType");
    const targetIdInput = document.getElementById("connTargetId");
    const submitBtn = document.getElementById("submitConnectionBtn");

    const openModal = (targetType, targetId, targetLabel) => {
        targetTypeInput.value = targetType;
        targetIdInput.value = targetId;
        modalTitle.textContent =
            targetType === "donor" ? "Direct Donor Message & Chat" : "Direct Donation Offer & Chat";
        modalSubtitle.textContent = `Connecting directly regarding: ${targetLabel}. No admin approval required.`;
        modalFeedback.hidden = true;
        modalFeedback.className = "modal-feedback";
        if (modalDirectReveal) {
            modalDirectReveal.hidden = true;
            modalDirectReveal.innerHTML = "";
        }
        form.reset();
        targetTypeInput.value = targetType;
        targetIdInput.value = targetId;
        modal.hidden = false;
        document.getElementById("connRequesterName")?.focus();
    };

    const closeModal = () => {
        modal.hidden = true;
    };

    document.querySelectorAll(".open-connection-modal").forEach((trigger) => {
        trigger.addEventListener("click", () => {
            openModal(
                trigger.getAttribute("data-target-type"),
                trigger.getAttribute("data-target-id"),
                trigger.getAttribute("data-target-label")
            );
        });
    });

    closeBtn?.addEventListener("click", closeModal);
    cancelBtn?.addEventListener("click", closeModal);
    modal.addEventListener("click", (e) => {
        if (e.target === modal) closeModal();
    });
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && !modal.hidden) closeModal();
    });

    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        modalFeedback.hidden = true;
        if (modalDirectReveal) {
            modalDirectReveal.hidden = true;
            modalDirectReveal.innerHTML = "";
        }

        const formData = new FormData(form);
        const phone = (formData.get("requester_phone") || "").toString().replace(/[\s\-\(\)\+]/g, "");
        if (!/^(91|0)?\d{10}$/.test(phone)) {
            showModalFeedback("Please enter a valid 10-digit contact number.", "error");
            return;
        }

        submitBtn.disabled = true;
        submitBtn.textContent = "Connecting...";

        try {
            const response = await fetch(form.action, {
                method: "POST",
                headers: {
                    "X-Requested-With": "XMLHttpRequest",
                },
                body: formData,
            });
            const data = await response.json();
            if (response.ok && data.success) {
                showModalFeedback(data.message, "success");
                renderDirectReveal(data);
                form.reset();
            } else {
                showModalFeedback(data.message || "Could not submit request. Please check your inputs.", "error");
            }
        } catch (err) {
            showModalFeedback("Network error occurred. Please try again.", "error");
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = "Connect Directly Now";
        }
    });

    function showModalFeedback(message, type) {
        modalFeedback.textContent = message;
        modalFeedback.className = `modal-feedback ${type}`;
        modalFeedback.hidden = false;
    }

    function renderDirectReveal(data) {
        if (!modalDirectReveal || !data.target_contact) return;
        const c = data.target_contact;
        modalDirectReveal.innerHTML = "";

        const heading = document.createElement("strong");
        heading.textContent = `${c.role}: ${c.name} (${c.blood_group})`;
        modalDirectReveal.appendChild(heading);

        const loc = document.createElement("p");
        loc.textContent = c.location || "";
        modalDirectReveal.appendChild(loc);

        const phoneLine = document.createElement("p");
        phoneLine.textContent = `Direct Phone: ${c.phone}`;
        modalDirectReveal.appendChild(phoneLine);

        if (c.email) {
            const emailLine = document.createElement("p");
            emailLine.textContent = `Email: ${c.email}`;
            modalDirectReveal.appendChild(emailLine);
        }

        const actions = document.createElement("div");
        actions.className = "direct-action-row";

        const callLink = document.createElement("a");
        callLink.href = `tel:${c.phone}`;
        callLink.className = "btn btn-primary btn-sm";
        callLink.textContent = "Call Directly";
        actions.appendChild(callLink);

        const waLink = document.createElement("a");
        waLink.href = `https://wa.me/91${c.phone}`;
        waLink.target = "_blank";
        waLink.rel = "noopener noreferrer";
        waLink.className = "btn btn-whatsapp btn-sm";
        waLink.textContent = "WhatsApp";
        actions.appendChild(waLink);

        if (data.direct_url) {
            const chatLink = document.createElement("a");
            chatLink.href = data.direct_url;
            chatLink.className = "btn btn-outline-red btn-sm";
            chatLink.textContent = "Open Direct Chat Room";
            actions.appendChild(chatLink);
        }

        modalDirectReveal.appendChild(actions);
        modalDirectReveal.hidden = false;
    }
}

/* --------------------------------------------------------------------------
   4b. Copy Phone / Chat Link Buttons
   -------------------------------------------------------------------------- */
function initCopyButtons() {
    document.addEventListener("click", async (e) => {
        const btn = e.target.closest(".copy-chip");
        if (!btn) return;
        const textToCopy = btn.getAttribute("data-copy");
        if (!textToCopy) return;

        const original = btn.textContent;
        try {
            if (navigator.clipboard && navigator.clipboard.writeText) {
                await navigator.clipboard.writeText(textToCopy);
            } else {
                const temp = document.createElement("textarea");
                temp.value = textToCopy;
                document.body.appendChild(temp);
                temp.select();
                document.execCommand("copy");
                temp.remove();
            }
            btn.textContent = "Copied!";
            setTimeout(() => {
                btn.textContent = original;
            }, 1800);
        } catch (err) {
            btn.textContent = "Copy failed";
            setTimeout(() => {
                btn.textContent = original;
            }, 1800);
        }
    });
}

/* --------------------------------------------------------------------------
   4c. Live Peer-to-Peer Direct Chat Room
   -------------------------------------------------------------------------- */
function initDirectChatRoom() {
    const panel = document.getElementById("directChatPanel");
    const chatForm = document.getElementById("directChatForm");
    const thread = document.getElementById("chatThread");
    if (!panel || !chatForm || !thread) return;

    const apiUrl = panel.getAttribute("data-api-url");
    const messageInput = document.getElementById("chatMessageInput");
    const sendBtn = document.getElementById("chatSendBtn");
    const statusBadge = document.getElementById("roomStatusBadge");

    const renderMessages = (messages) => {
        thread.innerHTML = "";
        if (!messages || messages.length === 0) {
            const empty = document.createElement("p");
            empty.className = "chat-empty";
            empty.textContent = "No messages yet. Start coordinating directly below!";
            thread.appendChild(empty);
            return;
        }
        messages.forEach((msg) => {
            const bubble = document.createElement("div");
            bubble.className = `chat-bubble chat-${msg.sender_role === "donor" ? "donor" : "patient"}`;

            const meta = document.createElement("div");
            meta.className = "chat-bubble-meta";

            const nameEl = document.createElement("strong");
            nameEl.textContent = msg.sender_name;
            meta.appendChild(nameEl);

            const roleEl = document.createElement("span");
            roleEl.className = "chat-role-tag";
            roleEl.textContent = msg.sender_role === "donor" ? "Donor" : "Patient / Attendant";
            meta.appendChild(roleEl);

            const timeEl = document.createElement("span");
            timeEl.className = "chat-time";
            timeEl.textContent = msg.created_at;
            meta.appendChild(timeEl);

            const textEl = document.createElement("p");
            textEl.className = "chat-text";
            textEl.textContent = msg.message;

            bubble.appendChild(meta);
            bubble.appendChild(textEl);
            thread.appendChild(bubble);
        });
        thread.scrollTop = thread.scrollHeight;
    };

    thread.scrollTop = thread.scrollHeight;

    chatForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const formData = new FormData(chatForm);
        const msgVal = (formData.get("message") || "").toString().trim();
        if (msgVal.length < 2) return;

        sendBtn.disabled = true;
        sendBtn.textContent = "Sending...";
        try {
            const resp = await fetch(chatForm.action, {
                method: "POST",
                headers: { "X-Requested-With": "XMLHttpRequest" },
                body: formData,
            });
            const data = await resp.json();
            if (resp.ok && data.success) {
                renderMessages(data.messages);
                if (messageInput) messageInput.value = "";
            }
        } catch (err) {
            // Fallback to normal form submit on unexpected network failure
            chatForm.submit();
        } finally {
            sendBtn.disabled = false;
            sendBtn.textContent = "Send";
        }
    });

    if (apiUrl) {
        setInterval(async () => {
            try {
                const resp = await fetch(apiUrl);
                if (!resp.ok) return;
                const data = await resp.json();
                if (data.success) {
                    renderMessages(data.messages);
                    if (statusBadge && data.status) {
                        statusBadge.textContent = data.status;
                    }
                }
            } catch (err) {
                // Silent retry on next interval
            }
        }, 5000);
    }
}

/* --------------------------------------------------------------------------
   5. Client-Side Form Validation Helpers
   -------------------------------------------------------------------------- */
function setFieldError(inputId, errorId, message) {
    const inputEl = document.getElementById(inputId);
    const errorEl = document.getElementById(errorId);
    if (errorEl) errorEl.textContent = message || "";
    if (inputEl) {
        if (message) inputEl.classList.add("input-invalid");
        else inputEl.classList.remove("input-invalid");
    }
    return !message;
}

function isValidPhoneValue(val) {
    const digits = (val || "").replace(/[\s\-\(\)\+]/g, "");
    return /^(91|0)?\d{10}$/.test(digits);
}

function isValidEmailValue(val) {
    return /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/.test((val || "").trim());
}

function initDonorRegistrationValidation() {
    const form = document.getElementById("donorRegistrationForm");
    if (!form) return;

    form.addEventListener("submit", (e) => {
        let valid = true;

        const fullName = document.getElementById("full_name").value.trim();
        valid &= setFieldError(
            "full_name",
            "err_full_name",
            fullName.length < 2 ? "Enter your full name (at least 2 characters)." : ""
        );

        const ageVal = parseInt(document.getElementById("age").value, 10);
        let ageErr = "";
        if (isNaN(ageVal)) ageErr = "Enter a valid age.";
        else if (ageVal < 18) ageErr = "Donors must be at least 18 years old.";
        else if (ageVal > 65) ageErr = "Voluntary donor age must be between 18 and 65.";
        valid &= setFieldError("age", "err_age", ageErr);

        const gender = document.getElementById("gender").value;
        valid &= setFieldError("gender", "err_gender", !gender ? "Please select gender." : "");

        const bg = document.getElementById("blood_group").value;
        valid &= setFieldError("blood_group", "err_blood_group", !bg ? "Please select a blood group." : "");

        const mobile = document.getElementById("mobile").value;
        valid &= setFieldError(
            "mobile",
            "err_mobile",
            !isValidPhoneValue(mobile) ? "Enter a valid 10-digit mobile number." : ""
        );

        const email = document.getElementById("email").value;
        valid &= setFieldError(
            "email",
            "err_email",
            !isValidEmailValue(email) ? "Enter a valid email address." : ""
        );

        const state = document.getElementById("state").value;
        valid &= setFieldError("state", "err_state", !state ? "Select your state." : "");

        const district = document.getElementById("district").value.trim();
        valid &= setFieldError("district", "err_district", !district ? "Enter your district." : "");

        const city = document.getElementById("city_village").value.trim();
        valid &= setFieldError("city_village", "err_city_village", !city ? "Enter your city or village." : "");

        const consent = document.getElementById("eligibilityConsent");
        const errConsent = document.getElementById("err_consent");
        if (consent && !consent.checked) {
            if (errConsent) errConsent.textContent = "Please confirm the age and medical verification notice.";
            valid = false;
        } else if (errConsent) {
            errConsent.textContent = "";
        }

        if (!valid) {
            e.preventDefault();
        }
    });
}

function initBloodRequestValidation() {
    const form = document.getElementById("bloodRequestForm");
    if (!form) return;

    form.addEventListener("submit", (e) => {
        let valid = true;

        const patient = document.getElementById("patient_name").value.trim();
        valid &= setFieldError(
            "patient_name",
            "err_patient_name",
            patient.length < 2 ? "Enter the patient's name." : ""
        );

        const bg = document.getElementById("req_blood_group").value;
        valid &= setFieldError(
            "req_blood_group",
            "err_req_blood_group",
            !bg ? "Select required blood group." : ""
        );

        const units = parseInt(document.getElementById("units_required").value, 10);
        valid &= setFieldError(
            "units_required",
            "err_units_required",
            isNaN(units) || units < 1 || units > 20 ? "Enter units between 1 and 20." : ""
        );

        const reqDate = document.getElementById("required_date").value;
        valid &= setFieldError(
            "required_date",
            "err_required_date",
            !reqDate ? "Select the required date." : ""
        );

        const hospital = document.getElementById("hospital_name").value.trim();
        valid &= setFieldError(
            "hospital_name",
            "err_hospital_name",
            hospital.length < 2 ? "Enter the hospital name." : ""
        );

        const phone = document.getElementById("contact_number").value;
        valid &= setFieldError(
            "contact_number",
            "err_contact_number",
            !isValidPhoneValue(phone) ? "Enter a valid 10-digit contact number." : ""
        );

        const state = document.getElementById("req_state").value;
        valid &= setFieldError("req_state", "err_req_state", !state ? "Select state." : "");

        const district = document.getElementById("req_district").value.trim();
        valid &= setFieldError("req_district", "err_req_district", !district ? "Enter district." : "");

        const city = document.getElementById("req_city").value.trim();
        valid &= setFieldError("req_city", "err_req_city", !city ? "Enter city or town." : "");

        if (!valid) {
            e.preventDefault();
        }
    });
}

function initContactFormValidation() {
    const form = document.getElementById("contactForm");
    if (!form) return;

    form.addEventListener("submit", (e) => {
        let valid = true;

        const name = document.getElementById("sender_name").value.trim();
        valid &= setFieldError("sender_name", "err_sender_name", name.length < 2 ? "Enter your name." : "");

        const email = document.getElementById("contact_email").value;
        valid &= setFieldError(
            "contact_email",
            "err_contact_email",
            !isValidEmailValue(email) ? "Enter a valid email address." : ""
        );

        const subject = document.getElementById("subject").value.trim();
        valid &= setFieldError("subject", "err_subject", subject.length < 3 ? "Enter a subject." : "");

        const message = document.getElementById("message").value.trim();
        valid &= setFieldError(
            "message",
            "err_message",
            message.length < 10 ? "Message must be at least 10 characters." : ""
        );

        if (!valid) {
            e.preventDefault();
        }
    });
}

/* --------------------------------------------------------------------------
   6. Admin Table Live Filter
   -------------------------------------------------------------------------- */
function initAdminTableSearch() {
    document.querySelectorAll(".admin-table-search").forEach((input) => {
        const tableId = input.getAttribute("data-table-target");
        const table = document.getElementById(tableId);
        if (!table) return;

        input.addEventListener("input", () => {
            const term = input.value.trim().toLowerCase();
            const rows = table.querySelectorAll("tbody tr");
            rows.forEach((row) => {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(term) ? "" : "none";
            });
        });
    });
}
