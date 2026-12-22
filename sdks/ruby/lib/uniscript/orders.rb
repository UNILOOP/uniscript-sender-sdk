module Uniscript
  class OrderSelection
    def quantity(entry, quantity:, unit:, **choices)
      resolve_offering(entry, body: choices.merge(quantity: quantity, unit: unit))
    end

    def dose(drug_concept_uuid:, frequency:, days_supply:, dose_variation_uuid: nil,
             dose_amount: nil, dose_unit: nil, **choices)
      if dose_amount.nil? != dose_unit.nil? || (dose_variation_uuid && dose_amount)
        raise ArgumentError, "Choose a variation or provide both dose amount and unit"
      end

      terms = { drug_concept_uuid: drug_concept_uuid, frequency: frequency, days_supply: days_supply,
                dose_variation_uuid: dose_variation_uuid, dose_amount: dose_amount, dose_unit: dose_unit }
      resolve_dose(body: choices.merge(terms.compact))
    end
  end

  class DraftPending < Error
    attr_reader :draft_id, :response

    def initialize(draft_id, response)
      @draft_id, @response = draft_id, response
      super("Patient choice pending")
    end
  end

  class Orders
    def build(external_order_id:, patient:, prescriber:, medications:, **fields)
      fields.merge(external_order_id: external_order_id, patient: patient,
                   prescriber: prescriber, medications: medications)
    end

    def track(submission, **options)
      data = submission.data
      return retrieve(data["order_uuid"]) if data["order_uuid"]

      unless submission.status == 202 && data["status"] == "awaiting_patient_selection"
        raise InvalidResponseError, "Expected an order or patient selection draft"
      end
      wait_for_draft(data.fetch("order_draft").fetch("uuid"), **options)
    end

    def wait_for_draft(id, timeout: 30, interval: 2)
      raise ArgumentError, "Invalid polling interval or timeout" unless interval.positive? && timeout >= 0

      deadline = Process.clock_gettime(Process::CLOCK_MONOTONIC) + timeout
      loop do
        draft = @client.order_drafts.retrieve(id)
        uuid = draft.data.dig("order", "uuid")
        return retrieve(uuid) if uuid

        remaining = deadline - Process.clock_gettime(Process::CLOCK_MONOTONIC)
        raise DraftPending.new(id, draft) if remaining <= interval

        sleep(interval)
      end
    end
  end
end
