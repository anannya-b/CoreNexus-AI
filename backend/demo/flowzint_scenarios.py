"""
Corenexus AI — FlowZint Demo Scenarios

Pre-built workflow scenarios specifically designed to showcase
Corenexus AI solving real FlowZint business problems.

These scenarios are used in the hackathon demo to show judges
that Corenexus AI understands and solves FlowZint's actual needs.
"""

from typing import Dict, List


# ── Demo Scenarios ────────────────────────────────────────────────────────

DEMO_SCENARIOS: List[Dict] = [
    {
        "id": "flowzint-competitor-analysis",
        "title": "🏆 FlowZint Competitor Analysis & Client Email",
        "description": "Research FlowZint's competitors in the Indian web development market, analyze their pricing and services, and draft a competitive analysis email for potential clients.",
        "input": "Research the top 5 web development companies in India similar to FlowZint (companies that offer websites, mobile apps, cloud hosting, and enterprise solutions). Analyze their pricing tiers, service offerings, and market positioning. Then draft a professional email to potential clients explaining why FlowZint is the best choice compared to these competitors.",
        "category": "Sales & Marketing",
        "agents_used": ["research", "analysis", "communication", "quality"],
        "expected_output": "Competitor research data, pricing comparison table, professional client email",
        "difficulty": "medium",
    },
    {
        "id": "flowzint-project-brief",
        "title": "📋 FlowZint Project Brief Generator",
        "description": "Generate a comprehensive project brief for a new web development project from client requirements.",
        "input": "A client wants a modern e-commerce website for their fashion brand with: product catalog with 500+ items, payment gateway integration (Razorpay and UPI), user accounts and wishlists, order tracking, admin dashboard with analytics, mobile-responsive design, and SEO optimization. Generate a detailed project brief with timeline, tech stack recommendations, cost estimate ranges, and a proposal email draft for the client.",
        "category": "Project Management",
        "agents_used": ["research", "analysis", "communication", "code", "quality"],
        "expected_output": "Detailed project brief, tech stack comparison, cost estimate, timeline, and client proposal",
        "difficulty": "medium",
    },
    {
        "id": "flowzint-content-strategy",
        "title": "📝 FlowZint Content & Marketing Strategy",
        "description": "Create a content marketing strategy for FlowZint's Pro Enterprise plan to attract more startup clients.",
        "input": "Research the latest trends in SaaS marketing and content strategy for IT service companies in India for 2026. Analyze what types of content (blog posts, case studies, social media, video) work best for B2B tech companies. Generate a month-long content calendar with specific topic ideas, target keywords, and a draft blog post about 'Why Indian Startups Need Custom Web Development in 2026'.",
        "category": "Marketing",
        "agents_used": ["research", "analysis", "communication", "quality"],
        "expected_output": "Content strategy report, monthly content calendar, blog post draft",
        "difficulty": "easy",
    },
    {
        "id": "flowzint-tech-evaluation",
        "title": "🔧 FlowZint Tech Stack Evaluation",
        "description": "Evaluate and compare modern tech stacks for FlowZint's next-generation platform upgrade.",
        "input": "Research and compare the following technology stacks for building a modern SaaS platform for web development services: (1) Next.js + Node.js + PostgreSQL, (2) React + Django + PostgreSQL, (3) Vue.js + FastAPI + MongoDB, (4) Angular + NestJS + MySQL. Analyze each for performance, developer experience, scalability, cost, and ecosystem. Generate a comparison report with charts and a recommendation with code architecture examples.",
        "category": "Technical",
        "agents_used": ["research", "analysis", "code", "quality"],
        "expected_output": "Tech stack comparison report with visualization data, code architecture examples, recommendation",
        "difficulty": "hard",
    },
    {
        "id": "flowzint-support-automation",
        "title": "💬 FlowZint Client Support Automation Plan",
        "description": "Design an AI-powered support automation system for FlowZint's client portal.",
        "input": "FlowZint currently handles client support through WhatsApp and their portal chat. Research best practices for AI-powered customer support in IT service companies. Analyze common support ticket categories (project updates, billing, technical issues, feature requests). Design a support automation plan that includes: FAQ automation, ticket categorization and routing, escalation matrix, and draft a support policy document. Also generate a Python code skeleton for a support ticket classifier.",
        "category": "Support & Operations",
        "agents_used": ["research", "analysis", "communication", "code", "quality"],
        "expected_output": "Support automation plan, ticket categorization system, policy document, code classifier",
        "difficulty": "hard",
    },
]


def get_all_scenarios() -> List[Dict]:
    """Get all demo scenarios."""
    return DEMO_SCENARIOS


def get_scenario(scenario_id: str) -> Dict:
    """Get a specific demo scenario by ID."""
    for scenario in DEMO_SCENARIOS:
        if scenario["id"] == scenario_id:
            return scenario
    return DEMO_SCENARIOS[0]  # Default to first


def get_quick_start_scenario() -> Dict:
    """Get the recommended scenario for a quick demo."""
    return get_scenario("flowzint-competitor-analysis")
