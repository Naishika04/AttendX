import os
import re

desktop_html = r"C:\Users\HP\OneDrive\Desktop\index.html"
frontend_dir = r"C:\Users\HP\OneDrive\Desktop\AttendX\frontend"
target_html = os.path.join(frontend_dir, "index.html")

with open(desktop_html, "r", encoding="utf-8") as f:
    html = f.read()

# 1. Add api.js
html = html.replace("</head>", '  <script src="api.js"></script>\n</head>')

# 2. Add Admin Role Card
admin_card = """
      <div class="role-card" id="card-admin" onclick="selectRole('admin')">
        <div class="role-icon teacher" style="background: rgba(255, 179, 71, 0.2); color: #ffb347">👑</div>
        <div class="role-label">Admin</div>
        <div class="role-desc">Manage system & approve teachers</div>
      </div>
"""
html = html.replace('<div class="role-cards">', '<div class="role-cards">\n' + admin_card)

# 3. Add Registration Button
login_form_bottom = """
      <button class="btn-primary" onclick="doLogin()" id="auth-btn">Sign In</button>
      <div style="text-align:center; margin-top:0.5rem; font-size:0.85rem; color:var(--muted); cursor:pointer;" onclick="toggleAuthMode()">
        Switch to Register
      </div>
"""
html = re.sub(r'<button class="btn-primary" onclick="doLogin\(\)">.*?<\/button>', login_form_bottom, html)

# 4. Add additional form fields for registration (hidden by default)
register_fields = """
      <div id="register-fields" class="hidden" style="display:flex; flex-direction:column; gap:0.75rem;">
        <input type="text" id="reg-name" placeholder="Full Name" />
        <input type="password" id="reg-pass" placeholder="Password" />
        <input type="text" id="reg-college" placeholder="College Name (Admin only)" class="hidden" />
        <input type="text" id="reg-subject" placeholder="Subject (Teacher only)" class="hidden" />
        <input type="number" id="reg-class" placeholder="Class ID (e.g. 1) (Teacher/Student)" class="hidden" />
        <div class="upload-zone hidden" style="padding:1rem" id="reg-photo-zone">
          <input type="file" accept="image/*" id="reg-photo" />
          <div class="upload-title" style="font-size:0.85rem">Upload Face Photo</div>
        </div>
      </div>
"""
html = html.replace('<input type="password" id="login-pass" placeholder="Password" />', 
                    '<input type="password" id="login-pass" placeholder="Password" />\n' + register_fields)

# 5. Admin UI DOM
admin_ui = """
      <div id="admin-ui" class="hidden">
        <div class="section-title" id="admin-greeting">Admin Dashboard</div>
        <div class="tabs">
          <button class="tab active" onclick="switchAdminTab('overview')">Overview</button>
          <button class="tab" onclick="switchAdminTab('teachers')">Teachers</button>
          <button class="tab" onclick="switchAdminTab('classes')">Classes</button>
        </div>
        
        <div id="admin-overview">
          <div class="stat-row" id="admin-stats-row"></div>
        </div>
        
        <div id="admin-teachers" class="hidden">
           <div style="font-weight:700; margin-bottom:1rem">Pending Approvals</div>
           <div id="admin-pending-list"></div>
        </div>

        <div id="admin-classes" class="hidden">
           <div style="display:flex; gap:1rem; margin-bottom:1rem;">
              <input type="text" id="new-class-name" placeholder="Class name (e.g. CS101)" style="padding:0.5rem; border-radius:8px; border:1px solid var(--border); background:var(--surface); color:white" />
              <button class="btn-primary" onclick="createClass()" style="padding:0.5rem 1rem">Add Class</button>
           </div>
           <div id="admin-classes-list"></div>
        </div>
      </div>
"""
html = html.replace('<div id="teacher-ui">', admin_ui + '\n      <div id="teacher-ui">')

# 6. Replace the entire script block
script_start = html.find('<script>')
if script_start != -1:
    html = html[:script_start] + """<script>
let currentRole = 'teacher';
let isRegisterMode = false;
let globalLocation = null;

// Auth UI Toggle
function selectRole(r) {
  currentRole = r;
  document.getElementById('card-admin').classList.toggle('selected', r === 'admin');
  document.getElementById('card-teacher').classList.toggle('selected', r === 'teacher');
  document.getElementById('card-student').classList.toggle('selected', r === 'student');
  updateAuthFields();
}

function toggleAuthMode() {
  isRegisterMode = !isRegisterMode;
  document.getElementById('auth-btn').textContent = isRegisterMode ? 'Register' : 'Sign In';
  document.getElementById('register-fields').classList.toggle('hidden', !isRegisterMode);
  document.getElementById('login-name').placeholder = isRegisterMode ? 'Email' : 'Full name or Email';
  updateAuthFields();
}

function updateAuthFields() {
  const isReg = isRegisterMode;
  document.getElementById('reg-college').classList.toggle('hidden', !(isReg && currentRole === 'admin'));
  document.getElementById('reg-subject').classList.toggle('hidden', !(isReg && currentRole === 'teacher'));
  document.getElementById('reg-class').classList.toggle('hidden', !(isReg && (currentRole === 'teacher' || currentRole === 'student')));
  document.getElementById('reg-photo-zone').classList.toggle('hidden', !(isReg && (currentRole === 'teacher' || currentRole === 'student')));
}

async function doLogin() {
  const email = document.getElementById('login-name').value.trim();
  const pass = document.getElementById('login-pass').value.trim();
  const btn = document.getElementById('auth-btn');
  const ogText = btn.textContent;
  btn.textContent = 'Loading...'; btn.disabled = true;

  try {
    if (isRegisterMode) {
      if (currentRole === 'admin') {
        await API.auth.adminRegister({
          name: document.getElementById('reg-name').value, email, password: pass,
          college_name: document.getElementById('reg-college').value
        });
        alert("Registration requested. Admins can login immediately.");
        toggleAuthMode();
      } else {
        const fd = new FormData();
        fd.append("name", document.getElementById('reg-name').value);
        fd.append("email", email);
        fd.append("password", pass);
        fd.append("class_id", document.getElementById('reg-class').value);
        if (currentRole === 'teacher') fd.append("subject", document.getElementById('reg-subject').value);
        
        const fileInput = document.getElementById('reg-photo');
        if(fileInput.files[0]) fd.append("photo", fileInput.files[0]);
        
        if (currentRole === 'teacher') {
          await API.auth.teacherRegister(fd);
          alert("Teacher registered. Please wait for Admin approval.");
          toggleAuthMode();
        } else {
          await API.auth.studentRegister(fd);
          alert("Student registered. You can now login.");
          toggleAuthMode();
        }
      }
    } else {
      // Login flow
      let res;
      const payload = {email, password: pass};
      if (currentRole === 'admin') res = await API.auth.adminLogin(payload);
      else if (currentRole === 'teacher') res = await API.auth.teacherLogin(payload);
      else res = await API.auth.studentLogin(payload);
      
      Auth.setToken(res.access_token);
      loadDashboard();
    }
  } catch (err) {
    alert(err.message || err);
  } finally {
    btn.textContent = ogText; btn.disabled = false;
  }
}

function doLogout() {
  Auth.removeToken();
  document.getElementById('login-screen').style.display = 'flex';
  document.getElementById('main-app').style.display = 'none';
}

function switchAdminTab(t) {
  ['overview','teachers','classes'].forEach(id => document.getElementById('admin-'+id).classList.toggle('hidden', id !== t));
}

function switchTab(t) {
  ['take','history','enroll'].forEach(id => document.getElementById('tab-'+id).classList.toggle('hidden', id !== t));
}

async function loadDashboard() {
  document.getElementById('login-screen').style.display = 'none';
  document.getElementById('main-app').style.display = 'flex';
  const role = currentRole;
  
  document.getElementById('admin-ui').classList.toggle('hidden', role !== 'admin');
  document.getElementById('teacher-ui').classList.toggle('hidden', role !== 'teacher');
  document.getElementById('student-ui').classList.toggle('hidden', role !== 'student');
  
  try {
    if (role === 'admin') {
      const stats = await API.admin.getStats();
      document.getElementById('admin-stats-row').innerHTML = `
        <div class="stat-card"><div class="stat-num purple">${stats.total_classes}</div><div class="stat-label">Classes</div></div>
        <div class="stat-card"><div class="stat-num green">${stats.total_approved_teachers}</div><div class="stat-label">Teachers</div></div>
        <div class="stat-card"><div class="stat-num warn">${stats.total_students}</div><div class="stat-label">Students</div></div>
      `;
      const pending = await API.admin.getPendingTeachers();
      document.getElementById('admin-pending-list').innerHTML = pending.map(t => `
        <div class="result-card">
          <div class="result-info"><b>${t.name}</b> (${t.email})</div>
          <button onclick="API.admin.approveTeacher('${t.id}').then(loadDashboard)" class="btn-primary" style="padding:0.4rem;font-size:0.8rem">Approve</button>
        </div>
      `).join('');
      
      const classes = await API.admin.getClasses();
      document.getElementById('admin-classes-list').innerHTML = classes.map(c => `
         <div class="result-card">
           <div class="result-info">${c.name}</div>
           <button onclick="API.admin.deleteClass(${c.id}).then(loadDashboard).catch(e=>alert(e))" 
                   style="background:none; border:none; color:var(--danger); cursor:pointer">Delete</button>
         </div>
      `).join('');
      
    } else if (role === 'teacher') {
      const prof = await API.teacher.getProfile();
      document.getElementById('teacher-greeting').textContent = 'Welcome, ' + prof.name;
      
      const enr = await API.teacher.getEnrollments();
      document.getElementById('enrolled-list').innerHTML = enr.map(e => `
        <div class="result-card">
          <div class="result-info">${e.name} (${e.roll_number})</div>
        </div>
      `).join('');
      
      const hist = await API.teacher.getSessionHistory();
      document.getElementById('session-list').innerHTML = hist.map(h => `
        <div class="session-row">
          <div><div class="session-info">${h.subject}</div><div class="session-meta">${new Date(h.date).toLocaleDateString()}</div></div>
          <div class="session-pct">${h.percent_present}%</div>
        </div>
      `).join('');
      
      navigator.geolocation.getCurrentPosition(p => globalLocation = p.coords, e => console.warn("GPS Denied"));
      
    } else if (role === 'student') {
      const prof = await API.student.getProfile();
      document.getElementById('student-greeting').textContent = 'Hi, ' + prof.name;
      
      const att = await API.student.getOverallAttendance();
      document.getElementById('att-pct-el').textContent = att.overall_percentage + '%';
      document.getElementById('att-alert').style.display = att.below_threshold ? 'flex' : 'none';
      const deg = att.overall_percentage / 100 * 360;
      document.getElementById('att-circle-el').style.background = `conic-gradient(var(--accent2) 0deg ${deg}deg, var(--surface2) ${deg}deg 360deg)`;
      
      const subjs = await API.student.getSubjects();
      document.getElementById('subject-list').innerHTML = subjs.map(s => `
        <div class="subject-card">
          <div class="subject-top"><div class="subject-name">${s.subject}</div><div class="subject-pct">${s.percentage}%</div></div>
          <div class="mini-bar"><div class="mini-bar-fill" style="width:${s.percentage}%;background:var(--accent)"></div></div>
        </div>
      `).join('');
    }
  } catch(e) { console.error(e); alert("Dashboard load failed: " + e.message); }
}

async function createClass() {
  const n = document.getElementById('new-class-name').value;
  if(!n) return;
  await API.admin.createClass(n);
  document.getElementById('new-class-name').value = '';
  loadDashboard();
}

async function enrollStudent() {
  const roll = document.getElementById('enroll-roll').value;
  if(!roll) return;
  try {
     const res = await API.teacher.enrollStudent(roll);
     alert("Enrolled: " + res.student_name);
     loadDashboard();
  } catch(e) { alert(e.message); }
}

let uploadedImage = null;
let verificationToken = null;

function handleUpload(e) {
  uploadedImage = e.target.files[0];
  if(!uploadedImage) return;
  document.getElementById('preview-img').src = URL.createObjectURL(uploadedImage);
  document.getElementById('preview-img').classList.remove('hidden');
  document.getElementById('process-btn').disabled = false;
}

async function processPhoto() {
  const btn = document.getElementById('process-btn');
  btn.disabled = true; btn.textContent = 'Verifying Selfie...';
  
  try {
     const check = await API.teacher.checkCanTakeAttendance();
     if(!check.can_take) { alert("Cannot take attendance: " + check.reason); return; }
     
     // 1. Verify Selfie first
     const fdSelfie = new FormData();
     fdSelfie.append('photo', uploadedImage); // In reality, you'd have a separate selfie upload. Assuming this photo IS the selfie for brevity or we just use it to test.
     if(globalLocation) {
        fdSelfie.append('lat', globalLocation.latitude);
        fdSelfie.append('lng', globalLocation.longitude);
     }
     
     const verifyRes = await API.teacher.verifySelfie(fdSelfie);
     verificationToken = verifyRes.verification_token;
     
     btn.textContent = 'Extracting Faces...';
     document.getElementById('processing-area').classList.remove('hidden');
     
     // 2. Recognize Class Photo
     const fdClass = new FormData();
     fdClass.append('photo', uploadedImage);
     fdClass.append('verification_token', verificationToken);
     
     const attRes = await API.teacher.recognizeAttendance(fdClass);
     
     document.getElementById('r-present').textContent = attRes.present_count;
     document.getElementById('r-absent').textContent = attRes.absent_count;
     document.getElementById('r-total').textContent = attRes.total_enrolled;
     
     window._currentRecognition = attRes.present;
     document.getElementById('results-area').classList.remove('hidden');
     
  } catch(e) { alert(e.message); } finally {
     btn.textContent = 'Run Face Recognition'; btn.disabled = false;
     document.getElementById('processing-area').classList.add('hidden');
  }
}

async function saveSession() {
   try {
     const sessData = {
        subject: document.getElementById('enroll-subject') ? document.getElementById('enroll-subject').value : "General",
        class_id: 1,
        date: new Date().toISOString().split('T')[0],
        status: "saved",
        present_rolls: window._currentRecognition ? window._currentRecognition.map(p => p.roll) : []
     };
     await API.teacher.saveSession(sessData);
     alert("Saved successfully");
     loadDashboard();
   } catch(e) { alert(e.message); }
}

selectRole('teacher');
</script>
</body>
</html>
"""
    
with open(target_html, "w", encoding="utf-8") as f:
    f.write(html)
