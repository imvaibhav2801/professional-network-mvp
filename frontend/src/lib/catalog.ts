/** Pick-from-list options used by onboarding and the profile editor. People can still add their own entries. */

export const INDUSTRIES = ["Technology & Software", "Artificial Intelligence & Data", "Healthcare & Life Sciences", "Education & Training", "Finance & Banking", "Insurance", "Marketing & Advertising", "Design & Creative", "Media & Entertainment", "Music & Performing Arts", "Fashion & Beauty", "Retail & E-commerce", "Manufacturing & Engineering", "Construction & Real Estate", "Agriculture & Food", "Hospitality & Tourism", "Legal & Compliance", "Sports & Fitness", "Government & Public Sector", "Non-profit & Social Impact", "Energy & Environment", "Transportation & Logistics", "Telecommunications", "Consulting & Professional Services", "Human Resources & Recruiting", "Science & Research", "Gaming", "Skilled Trades & Services", "Other"];

export const IDENTITY_TYPES = ["Student", "Graduate", "Employee", "Founder", "Entrepreneur", "Freelancer", "Consultant", "Business owner", "Creator / Artist", "Educator", "Researcher", "Skilled professional", "Service provider", "Other"];

export const EXPERIENCE_STAGES = ["Exploring", "Entry-level", "1–3 years", "3–5 years", "5–10 years", "10+ years", "Prefer not to say"];

export const PRONOUNS = ["she/her", "he/him", "they/them", "she/they", "he/they", "Prefer not to say"];

export const ROLE_SUGGESTIONS = ["Software Engineer", "Product Manager", "Product Designer", "UX Researcher", "Data Scientist", "Data Analyst", "Machine Learning Engineer", "Marketing Manager", "Content Creator", "Founder", "Co-founder", "Freelance Designer", "Consultant", "Teacher", "Professor", "Researcher", "Doctor", "Nurse", "Accountant", "Financial Analyst", "Lawyer", "HR Manager", "Recruiter", "Sales Manager", "Business Analyst", "Project Manager", "Photographer", "Musician", "Writer", "Architect", "Civil Engineer", "Mechanical Engineer", "Electrician", "Chef", "Student"];

export const CITIES = ["Bengaluru, India", "Mumbai, India", "Delhi, India", "Hyderabad, India", "Chennai, India", "Pune, India", "Kolkata, India", "Ahmedabad, India", "Jaipur, India", "Kochi, India", "Chandigarh, India", "Gurugram, India", "Noida, India", "Remote", "Singapore", "Dubai, UAE", "London, UK", "Manchester, UK", "New York, USA", "San Francisco, USA", "Austin, USA", "Seattle, USA", "Toronto, Canada", "Vancouver, Canada", "Sydney, Australia", "Melbourne, Australia", "Berlin, Germany", "Amsterdam, Netherlands", "Paris, France", "Lagos, Nigeria", "Nairobi, Kenya", "Cape Town, South Africa", "São Paulo, Brazil", "Mexico City, Mexico", "Tokyo, Japan", "Seoul, South Korea", "Dhaka, Bangladesh", "Colombo, Sri Lanka", "Kathmandu, Nepal"];

export const SKILL_GROUPS: Record<string, string[]> = {
  "Technology": ["JavaScript", "TypeScript", "Python", "Java", "C++", "Go", "React", "Next.js", "Node.js", "SQL", "PostgreSQL", "AWS", "Docker", "Git", "Cybersecurity", "DevOps", "Mobile development", "Web development", "Cloud computing", "System design"],
  "Data & AI": ["Machine learning", "Deep learning", "Data analysis", "Data visualisation", "Prompt engineering", "Natural language processing", "Computer vision", "Statistics", "Excel", "Power BI", "Tableau"],
  "Design & Creative": ["UI design", "UX research", "Figma", "Graphic design", "Branding", "Illustration", "Video editing", "Photography", "Animation", "Copywriting", "Storytelling", "Music production", "Singing", "Songwriting"],
  "Business": ["Product management", "Strategy", "Project management", "Business development", "Sales", "Marketing", "SEO", "Social media", "Content marketing", "Fundraising", "Financial modelling", "Accounting", "Operations", "Customer success", "Negotiation", "Market research", "Entrepreneurship"],
  "People & Leadership": ["Leadership", "Public speaking", "Mentoring", "Teaching", "Coaching", "Team building", "Communication", "Facilitation", "Recruiting", "Community building", "Critical thinking", "Problem solving"],
  "Health & Science": ["Clinical care", "Public health", "Research methods", "Laboratory skills", "Nutrition", "Mental health", "Biotechnology", "Medical writing", "Fitness coaching"],
  "Trades & Services": ["Carpentry", "Electrical work", "Plumbing", "Welding", "Cooking", "Event planning", "Tailoring", "Farming", "Driving & logistics", "Interior design", "Customer service"],
  "Law & Policy": ["Contract law", "Compliance", "Policy analysis", "Intellectual property", "Grant writing", "Advocacy"],
};
export const ALL_SKILLS = Object.values(SKILL_GROUPS).flat();

export const INTERESTS = ["Artificial intelligence", "Startups", "Entrepreneurship", "Education", "Climate & sustainability", "Healthcare innovation", "Design thinking", "Music", "Film & storytelling", "Books & writing", "Photography", "Travel", "Sports", "Fitness & wellness", "Gaming", "Open source", "Investing", "Personal finance", "Social impact", "Mentoring", "Public speaking", "Robotics", "Space & science", "Food & cooking", "Fashion", "Art & culture", "Podcasts", "Productivity", "Remote work", "Women in leadership", "Youth empowerment", "Rural development", "Cybersecurity", "Blockchain", "Philosophy", "History", "Languages", "Parenting", "Volunteering", "Community building"];

export const GOALS = ["Meet professionals", "Find a mentor", "Offer mentorship", "Learn a new skill", "Find collaborators", "Share knowledge", "Explore partnerships", "Build a community", "Find clients", "Find gigs or auditions", "Showcase my work", "Find suppliers or customers", "Hire talent", "Find a job", "Find co-founders", "Raise funding"];

export const EMPLOYMENT_TYPES = ["Full-time", "Part-time", "Self-employed", "Freelance", "Contract", "Internship", "Apprenticeship", "Volunteer", "Founder", "Other"];

export const DEGREES = ["High school", "Diploma", "Certificate programme", "Associate degree", "Bachelor's degree", "Master's degree", "MBA", "Doctorate (PhD)", "Professional qualification", "Bootcamp", "Online course", "Apprenticeship", "Self-taught", "Other"];

export const LANGUAGES = ["English", "Hindi", "Bengali", "Tamil", "Telugu", "Marathi", "Gujarati", "Kannada", "Malayalam", "Punjabi", "Urdu", "Odia", "Spanish", "French", "German", "Portuguese", "Arabic", "Mandarin Chinese", "Japanese", "Korean", "Russian", "Italian", "Swahili", "Indonesian"];
export const LANGUAGE_LEVELS = ["Elementary", "Conversational", "Professional working", "Fluent", "Native"];

export const AVAILABILITY = ["Open to opportunities", "Available for freelance work", "Available for collaborations", "Hiring", "Open to mentoring", "Looking for a mentor", "Not available right now"];

export const LINK_LABELS = ["Personal website", "Portfolio", "LinkedIn", "GitHub", "Behance", "Dribbble", "YouTube", "Instagram", "X (Twitter)", "Medium / Blog", "Spotify / SoundCloud", "Booking page", "Other"];

export const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const YEARS = (() => { const y = new Date().getFullYear(); return Array.from({ length: 60 }, (_, i) => String(y + 6 - i)); })();

/** How complete a profile is, with what to add next. Used by the editor and the profile page. */
export function profileStrength(p: { headline?: string; industry?: string; role?: string; location?: string; about?: string; skills?: string[]; interests?: string[]; goals?: string[]; experience?: unknown[]; education?: unknown[]; hasPhoto?: boolean; languages?: unknown[]; links?: unknown[] }) {
  const checks: [boolean, string, number][] = [
    [!!p.hasPhoto, "Add a profile photo", 15],
    [(p.headline || "").trim().length >= 10, "Write a headline", 10],
    [!!p.industry, "Choose your industry", 5],
    [!!p.role, "Add your role", 5],
    [!!p.location, "Add your location", 5],
    [(p.about || "").trim().length >= 80, "Write an About summary (80+ characters)", 15],
    [(p.skills?.length || 0) >= 5, "Add at least 5 skills", 15],
    [(p.interests?.length || 0) >= 3, "Pick 3 interests", 5],
    [(p.goals?.length || 0) >= 1, "Say what you want from Crosslore", 5],
    [(p.experience?.length || 0) >= 1, "Add an experience or role", 10],
    [(p.education?.length || 0) >= 1, "Add education or learning", 5],
    [(p.languages?.length || 0) >= 1 || (p.links?.length || 0) >= 1, "Add a language or link", 5],
  ];
  const score = checks.reduce((n, [ok, , w]) => n + (ok ? w : 0), 0);
  const level = score >= 90 ? "All-star" : score >= 70 ? "Strong" : score >= 40 ? "Intermediate" : "Beginner";
  return { score, level, next: checks.filter(([ok]) => !ok).map(([, label]) => label) };
}
