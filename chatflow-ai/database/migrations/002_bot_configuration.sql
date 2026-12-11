
BEGIN;

-- 1. BUSINESS SETTINGS
CREATE TABLE business_settings (
    business_id UUID PRIMARY KEY
        REFERENCES businesses(id) ON DELETE CASCADE,

    timezone VARCHAR(100) NOT NULL DEFAULT 'Asia/Kolkata',
    default_language VARCHAR(10) NOT NULL DEFAULT 'en',

    supported_languages JSONB NOT NULL
        DEFAULT '["en"]'::JSONB
        CHECK (jsonb_typeof(supported_languages) = 'array'),

    working_hours JSONB NOT NULL DEFAULT '{}'::JSONB
        CHECK (jsonb_typeof(working_hours) = 'object'),

    settings JSONB NOT NULL DEFAULT '{}'::JSONB
        CHECK (jsonb_typeof(settings) = 'object'),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- 2. BOT CONFIGURATIONS
CREATE TABLE bot_configurations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    business_id UUID NOT NULL
        REFERENCES businesses(id) ON DELETE CASCADE,

    name VARCHAR(150) NOT NULL,

    status VARCHAR(20) NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'published', 'paused')),

    active_version_id UUID,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (id, business_id)
);

CREATE INDEX idx_bot_configurations_business
    ON bot_configurations (business_id);


-- 3. BOT CONFIG VERSIONS
CREATE TABLE bot_config_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    business_id UUID NOT NULL
        REFERENCES businesses(id) ON DELETE CASCADE,

    bot_configuration_id UUID NOT NULL,
    version_number INTEGER NOT NULL
        CHECK (version_number > 0),

    status VARCHAR(20) NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'published', 'archived')),

    configuration JSONB NOT NULL
        CHECK (jsonb_typeof(configuration) = 'object'),

    published_at TIMESTAMPTZ,
    created_by_user_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (bot_configuration_id, version_number),
    UNIQUE (id, bot_configuration_id, business_id),

    FOREIGN KEY (bot_configuration_id, business_id)
        REFERENCES bot_configurations (id, business_id)
        ON DELETE CASCADE,

    FOREIGN KEY (created_by_user_id, business_id)
        REFERENCES business_members (user_id, business_id)
);

CREATE INDEX idx_bot_config_versions_business
    ON bot_config_versions (business_id, bot_configuration_id);


-- Active version must belong to the same bot and business.
ALTER TABLE bot_configurations
    ADD CONSTRAINT fk_bot_active_version
    FOREIGN KEY (active_version_id, id, business_id)
    REFERENCES bot_config_versions (
        id, bot_configuration_id, business_id
    );


-- 4. KNOWLEDGE ITEMS: FAQs AND INSTRUCTIONS
CREATE TABLE knowledge_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    business_id UUID NOT NULL
        REFERENCES businesses(id) ON DELETE CASCADE,

    bot_configuration_id UUID,

    item_type VARCHAR(30) NOT NULL DEFAULT 'faq'
        CHECK (item_type IN ('faq', 'instruction', 'policy')),

    question TEXT,
    answer TEXT NOT NULL,

    status VARCHAR(20) NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'inactive')),

    metadata JSONB NOT NULL DEFAULT '{}'::JSONB
        CHECK (jsonb_typeof(metadata) = 'object'),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    FOREIGN KEY (bot_configuration_id, business_id)
        REFERENCES bot_configurations (id, business_id)
        ON DELETE CASCADE,

    CHECK (item_type <> 'faq' OR question IS NOT NULL)
);

CREATE INDEX idx_knowledge_business_status
    ON knowledge_items (business_id, status);

COMMIT;
